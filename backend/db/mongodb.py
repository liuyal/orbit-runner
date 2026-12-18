# ================================================================
# Orbit API
# Description: FastAPI backend for the Orbit application.
# Author: Jerry
# License: MIT
# ================================================================

# db/mongodb.py

import asyncio
import logging

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import ReturnDocument, UpdateOne

from backend.app.app_def import (
    MONGODB_URL,
    MONGODB_HOST,
    MONGODB_PORT,
    MONGODB_USER,
    DB_ALL
)
from backend.db.db import (
    DatabaseClient,
    DBType,
    DBMode
)


class MongoClient(DatabaseClient):

    def __init__(self,
                 db_url: str = MONGODB_URL,
                 db_type: DBType = DBType.MONGODB,
                 db_mode: DBMode = DBMode.DEBUG):
        """ Initialize the MongoDB client. """

        super().__init__(db_url, db_type, db_mode)

    def _convert_object_id(self, doc: dict) -> dict:
        """Convert ObjectId to string in a MongoDB document."""

        if doc and "_id" in doc and isinstance(doc["_id"], ObjectId):
            doc["_id"] = str(doc["_id"])

        return doc

    async def connect(self):
        """Get the MongoDB client with optional authentication."""

        logging.info(f"Connecting to MongoDB "
                     f"at {MONGODB_HOST}:{MONGODB_PORT} "
                     f"with user '{MONGODB_USER}'")

        self._db_client = AsyncIOMotorClient(self._db_url, maxPoolSize=50)

    async def close(self):
        """ Disconnect from the database. """

        logging.info(f"Closing MongoDB connection "
                     f"at {MONGODB_HOST}:{MONGODB_PORT}")

        if self._db_client is not None:
            self._db_client.close()

    async def _configure(self, **kwargs) -> None:
        """Internal configure implementation (called by configure with retry)."""

        if "clean_db" in kwargs:
            for db in kwargs["clean_db"]:
                # Clean up database
                await self._db_client.drop_database(db.name)

        for db in DB_ALL:
            # Initialize the database
            if db.name not in await self._db_client.list_database_names():
                await self._db_client[db.name].drop_collection("init")
                await self._db_client[db.name].create_collection("init")

            # Initialize required collections
            collections = await self._db_client[db.name].list_collection_names()

            # create collections with schema validation if not exist
            for collection in db.collections:
                if collection.name not in collections:
                    await self._db_client[db.name].create_collection(
                        collection.name,
                        validator={"$jsonSchema": collection.schema}
                    )
                for index in ([collection.index] if collection.index else []) + collection.extra_indexes:
                    await self._db_client[db.name][collection.name].create_index(
                        keys=index.keys,
                        name=index.index_name,
                        unique=index.unique
                    )

    async def configure(self, **kwargs) -> None:
        """ Configure database connection parameters. """

        max_attempts = 3
        for attempt in range(1, max_attempts + 1):
            try:
                await self._configure(**kwargs)
                return

            except Exception as e:
                if attempt == max_attempts:
                    raise

                wait = attempt * 0.5
                logging.warning(f"configure() attempt {attempt} failed ({e}); "
                                f"retrying in {wait}s…")

                await asyncio.sleep(wait)

    async def export(self, db_name: str, **kwargs) -> dict:
        """Export the entire contents of a database as a dict. """

        db = self._db_client[db_name]
        export_data = {}
        collection_names = await db.list_collection_names()
        for collection_name in collection_names:
            cursor = db[collection_name].find({})
            documents = await cursor.to_list(length=None)
            documents = [self._convert_object_id(doc) for doc in documents]
            export_data[collection_name] = documents
        return export_data

    async def list_collections(self, db_name: str) -> list:
        """List collection names for a database."""

        db = self._db_client[db_name]
        return await db.list_collection_names()

    async def export_collection_stream(self, db_name: str, collection_name: str, **kwargs):
        """Yield documents from a single collection one at a time. """

        cursor = self._db_client[db_name][collection_name].find({})
        async for doc in cursor:
            yield self._convert_object_id(doc)

    async def create(self, db_name: str, table: str, data: dict) -> bool:
        """Insert a new record into the database."""

        await self._db_client[db_name][table].insert_one(data)
        return True

    async def upsert(self, db_name: str, table: str, data: dict, query: dict) -> bool:
        """Insert a record if no record matches the query, otherwise update it."""

        await self._db_client[db_name][table].update_one(query, {"$set": data}, upsert=True)
        return True

    async def upsert_many(self, db_name: str, table: str, field: str, values: list) -> None:
        """Insert each value as {field: value} if missing, in a single unordered bulk write."""

        if not values:
            return
        await self._db_client[db_name][table].bulk_write(
            [UpdateOne({field: v}, {"$setOnInsert": {field: v}}, upsert=True) for v in values],
            ordered=False
        )

    async def upsert_each(self, db_name: str, table: str, key: str, docs: list) -> None:
        """Upsert each doc keyed on its `key` field, in a single unordered bulk write."""

        if not docs:
            return
        await self._db_client[db_name][table].bulk_write(
            [UpdateOne({key: d[key]}, {"$set": d}, upsert=True) for d in docs],
            ordered=False
        )

    async def increment(self, db_name: str, table: str, query: dict, counters: dict) -> bool:
        """Atomically $inc counter fields on the record matching query, creating it if missing."""

        await self._db_client[db_name][table].update_one(query, {"$inc": counters}, upsert=True)
        return True

    async def count(self, db_name: str, table: str, query: dict) -> int:
        """Count records in the database matching the query."""

        return await self._db_client[db_name][table].count_documents(query)

    async def find(self, db_name: str, table: str, query: dict, projection: dict | None = None) -> list:
        """Retrieve records from the database."""

        cursor = self._db_client[db_name][table].find(query, projection)
        results = await cursor.to_list()
        results = [self._convert_object_id(p) for p in results]
        return results

    async def find_one(self, db_name: str, table: str, query: dict,
                       sort: list | None = None, projection: dict | None = None) -> dict:
        """Retrieve a single record from the database."""

        result = await self._db_client[db_name][table].find_one(query, projection, sort=sort)
        result = self._convert_object_id(result)
        return result

    async def update(self, db_name: str, table: str, data: dict, query: dict) -> tuple:
        """Update records in the database."""

        result = await self._db_client[db_name][table].update_many(query, {"$set": data})
        return result, result.matched_count

    async def delete(self, db_name: str, table: str, query: dict) -> tuple:
        """Delete records from the database."""

        result = await self._db_client[db_name][table].delete_many(query)
        return result, result.deleted_count

    async def delete_one(self, db_name: str, table: str, query: dict) -> tuple:
        """Delete records from the database."""

        result = await self._db_client[db_name][table].delete_one(query)
        return result, result.deleted_count

    async def get_next_sequence(self, db_name: str, sequence_name: str) -> int:
        """Return the next integer in a named atomic counter sequence."""

        result = await self._db_client[db_name]["counters"].find_one_and_update(
            {"_id": sequence_name},
            {"$inc": {"seq": 1}},
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        return int(result["seq"])

    async def sync_sequence(self, db_name: str, sequence_name: str, min_value: int) -> None:
        """Advance the named counter to at least min_value."""

        await self._db_client[db_name]["counters"].update_one(
            {"_id": sequence_name},
            {"$max": {"seq": min_value}},
            upsert=True,
        )

    async def distinct(self, db_name: str, table: str, field: str, query: dict | None = None) -> list:
        """Retrieve unique values of a field, optionally filtered by query."""

        return await self._db_client[db_name][table].distinct(field, query or {})

    async def aggregate(self, db_name: str, table: str, pipeline: list) -> list:
        """Run an aggregation pipeline and return the results."""

        cursor = self._db_client[db_name][table].aggregate(pipeline)
        return await cursor.to_list(length=None)

    async def execute_raw(self, command, *args, **kwargs):
        """ Execute a raw query or command"""

"""
Milvus Vector DB client for face embeddings.
Collection: face_embeddings
Schema: embedding_id (pk), employee_id, tenant_id, embedding (FLOAT_VECTOR 512)
"""
import os
import json
from typing import Optional, List, Tuple

import numpy as np
from pymilvus import (
    connections, Collection, CollectionSchema, FieldSchema, DataType,
    utility, MilvusException
)
import structlog

logger = structlog.get_logger()

MILVUS_HOST = os.getenv("MILVUS_HOST", "milvus")
MILVUS_PORT = int(os.getenv("MILVUS_PORT", "19530"))
COLLECTION_NAME = os.getenv("MILVUS_COLLECTION_FACES", "face_embeddings")
EMBEDDING_DIM = 512
SIMILARITY_THRESHOLD = float(os.getenv("FACE_SIMILARITY_THRESHOLD", "0.4"))


class MilvusClient:
    _collection: Optional[Collection] = None

    @classmethod
    async def initialize(cls):
        """Connect to Milvus and create/load the face_embeddings collection."""
        try:
            connections.connect(
                alias="default",
                host=MILVUS_HOST,
                port=MILVUS_PORT,
            )
            logger.info("Connected to Milvus", host=MILVUS_HOST, port=MILVUS_PORT)
            cls._collection = cls._ensure_collection()
            cls._collection.load()
            logger.info("Milvus collection loaded", collection=COLLECTION_NAME)
        except MilvusException as e:
            logger.error("Milvus initialization failed", error=str(e))

    @classmethod
    def _ensure_collection(cls) -> Collection:
        """Create collection if it doesn't exist."""
        if utility.has_collection(COLLECTION_NAME):
            return Collection(COLLECTION_NAME)

        schema = CollectionSchema(
            fields=[
                FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
                FieldSchema(name="employee_id", dtype=DataType.VARCHAR, max_length=100),
                FieldSchema(name="tenant_id", dtype=DataType.VARCHAR, max_length=100),
                FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=EMBEDDING_DIM),
            ],
            description="AttendX face embeddings for employee recognition",
        )
        collection = Collection(name=COLLECTION_NAME, schema=schema)

        # Create IVF_FLAT index for cosine similarity search
        index_params = {
            "metric_type": "COSINE",
            "index_type": "IVF_FLAT",
            "params": {"nlist": 1024},
        }
        collection.create_index(field_name="embedding", index_params=index_params)
        logger.info("Milvus collection created", collection=COLLECTION_NAME)
        return collection

    @classmethod
    async def insert_embedding(
        cls,
        employee_id: str,
        tenant_id: str,
        embedding: np.ndarray,
    ) -> str:
        """Insert a face embedding and return the Milvus record ID."""
        collection = cls._collection
        if collection is None:
            raise RuntimeError("Milvus collection not initialized")

        data = [
            [employee_id],        # employee_id
            [tenant_id or ""],    # tenant_id
            [embedding.tolist()], # embedding
        ]
        result = collection.insert(data)
        milvus_id = str(result.primary_keys[0])
        collection.flush()
        logger.info("Face embedding inserted", employee_id=employee_id, milvus_id=milvus_id)
        return milvus_id

    @classmethod
    async def search_by_employee(
        cls,
        employee_id: str,
        query_embedding: np.ndarray,
        top_k: int = 1,
    ) -> List[Tuple[str, float]]:
        """
        Search for the most similar embedding for a specific employee.
        Returns list of (milvus_id, similarity_score).
        """
        collection = cls._collection
        if collection is None:
            return []

        search_params = {
            "metric_type": "COSINE",
            "params": {"nprobe": 16},
        }
        results = collection.search(
            data=[query_embedding.tolist()],
            anns_field="embedding",
            param=search_params,
            limit=top_k,
            expr=f'employee_id == "{employee_id}"',
            output_fields=["employee_id"],
        )

        matches = []
        for hit in results[0]:
            matches.append((str(hit.id), float(hit.distance)))
        return matches

    @classmethod
    async def delete_by_employee(cls, employee_id: str) -> None:
        """Delete all embeddings for an employee (for update)."""
        collection = cls._collection
        if collection is None:
            return
        collection.delete(f'employee_id == "{employee_id}"')
        collection.flush()
        logger.info("Face embeddings deleted", employee_id=employee_id)

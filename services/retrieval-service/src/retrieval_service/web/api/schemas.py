from typing import Annotated, Literal
from pydantic import Field, StrictBool, StrictStr, field_validator, model_validator
from birads_common.validation import (APIModel, Category, NonEmptyText, Number, Probability, Timestamp)


class ChunkSearchRequest(APIModel):
    text: NonEmptyText


class Chunk(APIModel):
    text: NonEmptyText
    document: StrictStr
    section: StrictStr


class ChunkSearchResponse(APIModel):
    chunks: list[Chunk]
    embedding: Annotated[list[Number], Field(min_length=1)]

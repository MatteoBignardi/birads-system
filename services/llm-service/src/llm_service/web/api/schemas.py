from typing import Annotated, Literal
from pydantic import Field, StrictBool, StrictStr, field_validator, model_validator
from birads_common.validation import (APIModel, Category, NonEmptyText, Number, Probability, Timestamp)


class GenerationRequest(APIModel):
    task: Literal["classification", "question_answering"]
    prompt: NonEmptyText


class GenerationResponse(APIModel):
    response: NonEmptyText

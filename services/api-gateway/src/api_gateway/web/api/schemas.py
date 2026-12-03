from typing import Annotated, Literal
from pydantic import Field, StrictBool, StrictStr, field_validator, model_validator
from birads_common.validation import (APIModel, Category, NonEmptyText, Number, Probability, Timestamp)


class ClassificationRequest(APIModel):
    report: NonEmptyText


class ClassificationResponse(APIModel):
    category: Category
    reasoning: NonEmptyText
    warnings: list[StrictStr]


class AnswerRequest(APIModel):
    question: NonEmptyText


class AnswerResponse(APIModel):
    answer: NonEmptyText
    warnings: list[StrictStr]


class DriftResult(APIModel):
    start_timestamp: Timestamp
    end_timestamp: Timestamp
    distance: Number
    distance_threshold: Number
    p_value: Probability
    p_value_threshold: Probability
    drift_detected: StrictBool

    @model_validator(mode="after")
    def chronological_order(self):
        if self.start_timestamp > self.end_timestamp:
            raise ValueError("start_timestamp must not follow end_timestamp")
        return self


class DriftAlert(DriftResult):
    drift_detected: Literal[True]

    @field_validator("drift_detected", mode="before")
    @classmethod
    def positive_boolean(cls, value):
        if value is not True:
            raise ValueError("Expected true")
        return value


class DriftResultsResponse(APIModel):
    results: list[DriftResult]


class DriftAlertsResponse(APIModel):
    alerts: list[DriftAlert]

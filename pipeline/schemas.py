from typing import Literal, Union

from pydantic import BaseModel, Field


class HeadingBlock(BaseModel):
    type: Literal["heading"]
    level: int = Field(ge=1, le=3)
    text: str


class ParagraphBlock(BaseModel):
    type: Literal["paragraph"]
    text: str
    bold: bool = False
    italic: bool = False
    colour: str | None = None


class TableBlock(BaseModel):
    type: Literal["table"]
    headers: list[str] = Field(min_length=1)
    rows: list[list[str]] = Field(min_length=1)


class DecisionTreeBlock(BaseModel):
    type: Literal["decision_tree"]
    rows: list[list[str]] = Field(min_length=1)
    # rows format: [[condition, outcome, explanation], ...]
    # Rendered as a table with fixed headers: Condition | Outcome | Explanation


class SpacerBlock(BaseModel):
    type: Literal["spacer"]


Block = Union[HeadingBlock, ParagraphBlock, TableBlock, DecisionTreeBlock, SpacerBlock]


class LectureDocument(BaseModel):
    lecture_code: str
    title: str
    blocks: list[Block]

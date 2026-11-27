
from pydantic import BaseModel, Field


class ReportSection(BaseModel):
    heading: str
    content: str
    source_urls: list[str] = Field(default_factory=list)


class WriterReport(BaseModel):
    title: str
    subtitle: str
    executive_summary: str
    sections: list[ReportSection]
    conclusion: str
    references: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    markdown_content: str

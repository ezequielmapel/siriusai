import operator
from typing import Annotated, TypedDict
from langchain_core.documents import Document
from langchain_core.messages import AIMessage, AnyMessage, SystemMessage
from langgraph.graph.message import add_messages

class PipelineState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    context: list[Document]
    is_safe: bool
    in_cache: bool
    is_token_suficient: bool
    total_tokens_used: Annotated[int, operator.add]

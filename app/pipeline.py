from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any, Optional

import logging

class Pipeline(ABC):
    
    @abstractmethod
    def set_next(self, handler: Pipeline) -> Pipeline:
        pass

    @abstractmethod
    def handle(self, request) -> Optional[str]:
        pass

class AbstractPipeline(Pipeline):
    _next_pipe: Pipeline | None = None

    def set_next(self, pipeline: Pipeline) -> Pipeline:
        self._next_pipe = pipeline
        return pipeline

    @abstractmethod
    def handle(self, request: Any) -> str | None:
        logging.info(f" - Handling request: {request}")
        if self._next_pipe:
            return self._next_pipe.handle(request)

        return None
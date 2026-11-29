from app.graph_pipeline_state import PipelineState

from typing import Optional


import time
import hashlib


class ResponseCache:
    """
        When in DEV enviroment, it uses the in-memory cache.
        In PRD,  it uses Redis.
    """
    
    def __init__(self, ttl_seconds: int = 300):
        self.ttl = ttl_seconds
        self.cache: dict[str, dict] = {}
        self._hits = 0
        self._misses = 0
        
    def _make_key(self, query: str) -> str:
        """
            Create a cache query from the normalized query.
        """
        
        print("Enter [ResponseCache._make_key]")
        normalized = query.lower().strip()
        return hashlib.sha256(normalized.encode()).hexdigest()
    
    def get(self, query: str) -> Optional[str]:
        """
        Get cached response if it exists and hasn't expired.
        """
        print("Init [ResponseCache.get]")
        print(f" - Cache for query: {query}")
        key = self._make_key(query.content)
        
        print(f" - Key: {key}")
        if key in self.cache:
            print(" - Found key")
            entry = self.cache[key]
            
            # Check TTL
            if time.time() - entry["timestamp"] < self.ttl:
                self._hits += 1
                return entry["response"]
            else:
                del self.cache[key]
        
        print("End [ResponseCache.get]")
        self._misses += 1
        return None
    
    def set(self, query: str, response: str) -> None:
        """
            Cache a response.
        """
        print("Init [ResponseCache.set]")
        key = self.cache[key] = {
            "response": response,
            "timestamp": time.time(),
            "query": query
        }
        print("End [ResponseCache.get]")
        
    def node(self, state: PipelineState):
        print("Init [ResponseCache.node]")
        ultima_msg = state["messages"][-1]
        result = self.get(ultima_msg)
        
        print(f" - State: {state}")
        print(f" - Result: {result}")
        
        print("End [ResponseCache.node]")
        return {"in_cache": result != None}
    
    def route(self, state: PipelineState):
        print("Init [ResponseCache.route]")
        print(" - State: {state}")
        print("End [ResponseCache.route]")
        
        return "in_cache" if state["in_cache"] else "not_in_cache"
        
    @property
    def stats(self) -> dict:
        """Cache perfomance statistics."""
        total = self._hits + self._misses
        hit_rate = self.hits / total if total > 0 else 0.0
        
        return {
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate": f"{hit_rate:.1%}",
            "cached_entries": len(self.cache)
        }
        
        
        
    
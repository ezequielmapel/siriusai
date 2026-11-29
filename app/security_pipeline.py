
from app.security import InputSanitizerException, PIIDetector, InputSanitizer, SecurityGuard, OutputValidator, PipelineException
from app.pipeline import AbstractPipeline
from app.budget_llm import BudgetLLM
from app.graph_pipeline_state import PipelineState

from langgraph.graph import StateGraph
from langchain_core.messages import AIMessage
import json



class InputSanitizerPipeline(AbstractPipeline):
    sanitizer = InputSanitizer()
    
    def __init__(self, result):
        self.result = result
        
    def handle(self, request: any):
        print("InputSanitizerPipeline.handle")
        print(f" - Handling text: {request}")
        
        # Step 1: check for injection
        is_safe, reason = self.sanitizer.check(request)
        print(f" - Is Safe: {is_safe}")
                    

        if not is_safe:
            self.result["blocked"] = True
            self.result["security_notes"].append(f"Input blocked: {reason}")
            raise InputSanitizerException([reason])
        
        # Step 2: clean input
        cleaned = self.sanitizer.sanitize(request)
        
        print(f" - cleaned text: {cleaned}")
        return super().handle(cleaned)
    
class PIIDetectorPipeline(AbstractPipeline):
    detector = PIIDetector()
    
    def __init__(self, result):
        self.result = result
    
    def handle(self, request: any):
        print("PIIDetectorPipeline.handle")
        print(f" - Handling text: {request}")
        
        cleaned = request
        pii_found = self.detector.detect(cleaned)
        
        print(f" - PII Found: {pii_found}")
                    
        if pii_found:
            cleaned = self.detector.mask(cleaned)
            self.result["security_notes"].append(
                f"Input PII masked: {list(pii_found.keys())}"
            )

        return super().handle(cleaned)


class SecurityGuardPipeline(AbstractPipeline):
    
    def __init__(self, result, llm: BudgetLLM):
        self.result = result
        self.guardAI = SecurityGuard(llm)
    
    def handle(self, request: any):
        is_safe, reason = self.guardAI.check(request)
        
        if not is_safe:
            self.result["blocked"] = True
            self.result["security_notes"].append(reason)
            raise PipelineException(f"SecurityGuardPipeline: {reason}")
        
        return super().handle(request)


class OutputValidatorPipeline(AbstractPipeline):
    def __init__(self, result):
        self.result = result
        self.outputValidator = OutputValidator()
    
    def handle(self, request: any):
        is_safe, result, reason = self.outputValidator.validate(request)
        
        if not is_safe:
            self.result["blocked"] = True
            self.result["security_notes"].append(reason)
            raise PipelineException(f"OutputValidatorPipeline: {reason}")

        return super().handle(result)
    
class SecurityPipeline:
    
    
    def __init__(self):
        self.result = {"blocked": False, "security_notes": [], "type": None}
        
        self._inputSanitizerPipeline = InputSanitizerPipeline(self.result)
        self._piiDetectorPipeline = PIIDetectorPipeline(self.result)
                
        self.set_pipeline()
                    
    
    def set_pipeline(self):
        self._inputSanitizerPipeline\
            .set_next(self._piiDetectorPipeline)
            
    def handle(self, text) -> dict:
        print("In [SecurityPipeline.handle]")
        print(f" - Handling text: {text}")
        try:
            self._inputSanitizerPipeline.handle(text)
        except PipelineException:
            self.result["type"] = "error"
        
        return self.result
    
    def route(self, state: PipelineState):
        print("In [SecurityPipeline.route]")
        print(f" - State: {state}")
        
        return "safe" if state["is_safe"] else "unsafe"
    
    def pre_security_node(self, state: PipelineState):
        print("In [SecurityPipeline.pre_security_node]")
        print(f" - State: {state}")
        ultima_msg = state["messages"][-1]
        print(f" - Ultima Msg: {ultima_msg}")
        texto = ultima_msg.content
        
        result = self.handle(texto)
        print(f" - Result: {result}")
    
        if result["type"] == "error":
            return {
                "is_safe": False,
                "messages": [AIMessage(content="Entrada bloqueada pela sanitização de segurança.")]
            }
            
        ultima_msg.content = texto
        return {"is_safe": True, "messages": [ultima_msg]}
            
"""
skills/calculator_skill.py
Instant arithmetic without opening any app.
"""
import json
import re
from typing import List, Dict, Any, Callable
from core.skill import Skill


class CalculatorSkill(Skill):

    @property
    def name(self) -> str:
        return "calculator_skill"

    def calculate(self, expression: str) -> str:
        try:
            # Normalize Hindi / spoken math words
            expr = expression.lower().strip()
            expr = re.sub(r'\bplus\b|\baur\b',       '+', expr)
            expr = re.sub(r'\bminus\b|\bghataao\b',  '-', expr)
            expr = re.sub(r'\bbaar\b|\btimes\b|\bguna\b|\bx\b', '*', expr)
            expr = re.sub(r'\bdivide\b|\bbhago\b|\bby\b', '/', expr)
            expr = re.sub(r'\bpercent\b|\bpratishat\b', '/100*', expr)
            expr = re.sub(r'\bpower\b|\bto\s+the\s+power\b|\bka\s+power\b', '**', expr)
            expr = re.sub(r'\bsqrt\b|\bvargmool\b', 'sqrt', expr)

            # Only allow safe characters
            if not re.match(r'^[\d\s\+\-\*\/\.\(\)sqrtpow%]+$', expr):
                return json.dumps({"status": "error",
                                   "message": "Yeh expression samajh nahi aaya."})

            import math
            safe_ns = {"sqrt": math.sqrt, "pow": math.pow, "__builtins__": {}}
            result = eval(expr, safe_ns)

            # Format nicely
            if isinstance(result, float) and result == int(result):
                result = int(result)
            return json.dumps({"status": "success",
                               "result": result,
                               "message": f"{expression} = {result}"})
        except ZeroDivisionError:
            return json.dumps({"status": "error", "message": "Zero se divide nahi kar sakte!"})
        except Exception as e:
            return json.dumps({"status": "error", "message": f"Calculation error: {e}"})

    def get_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "calculate",
                    "description": (
                        "Perform arithmetic. Use for '15 plus 27', '100 divide 4', "
                        "'kya hoga 50 minus 13', '5 baar 6'."
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "expression": {"type": "string",
                                           "description": "Math expression to evaluate"}
                        },
                        "required": ["expression"]
                    }
                }
            }
        ]

    def get_functions(self) -> Dict[str, Callable]:
        return {"calculate": self.calculate}

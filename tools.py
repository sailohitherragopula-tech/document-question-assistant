"""The two tools that the language model is allowed to use.

The model cannot run anything itself. It can only ask for a tool by name.
Our Python code runs the tool and sends the result back.
"""

import ast
import operator

# This description is sent to the model so that it knows what it can ask for.
TOOL_DESCRIPTIONS = [
    {
        "type": "function",
        "function": {
            "name": "search_document",
            "description": "Search the document for more passages. Use short key words.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string", "description": "Key words to look for"}},
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculator",
            "description": "Work out arithmetic, for example 12 * 50 + 200.",
            "parameters": {
                "type": "object",
                "properties": {"expression": {"type": "string", "description": "Numbers and + - * / ( )"}},
                "required": ["expression"],
            },
        },
    },
]

ALLOWED_OPERATIONS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def calculate(expression):
    """Work out simple arithmetic.

    Python's eval() would be shorter, but it would run any code the model wrote.
    This version accepts only numbers and the operations listed above.
    """

    def work_out(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in ALLOWED_OPERATIONS:
            return ALLOWED_OPERATIONS[type(node.op)](work_out(node.left), work_out(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in ALLOWED_OPERATIONS:
            return ALLOWED_OPERATIONS[type(node.op)](work_out(node.operand))
        raise ValueError("only numbers and + - * / ( ) are allowed")

    if len(expression) > 200:
        raise ValueError("the expression is too long")
    answer = work_out(ast.parse(expression.replace(",", "").strip(), mode="eval").body)
    answer = round(answer, 6)
    return int(answer) if answer == int(answer) else answer  # 21000 and not 21000.0

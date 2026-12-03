from dataclasses import dataclass


@dataclass(slots=True)
class Node: 
    id: str
    attrs: dict

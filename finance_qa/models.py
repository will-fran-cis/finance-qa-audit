from dataclasses import dataclass



@dataclass
class Question: 
    id: str
    question: str
    topic: str
    answer: str
    source_url: str
    difficulty: str

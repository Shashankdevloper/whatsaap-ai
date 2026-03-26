"""
skills/jokes_skill.py
Random Hindi jokes and motivational quotes.
"""
import json
import random
from typing import List, Dict, Any, Callable
from core.skill import Skill

JOKES = [
    "Teacher: Ramu, ek sentence mein 'politics' ka use karo.\nRamu: Mera bhai neta hai, woh politics mein hai, isliye hamare ghar mein roz 'poly' aur 'tics' hoti hai!",
    "Doctor: Aapko kya problem hai?\nMakhan: Jab main so jaata hoon toh mujhe neend aa jaati hai!",
    "Papa: Beta, 10 se 1 tak ginanaa seekho.\nBeta: 10, 9, 8, 7, 6, 5, 4, 3, 2, 1.\nPapa: Wah beta! Ab 1 se 10 tak?\nBeta: Ulta kar lo!",
    "Santa: Banta, tu roz subah 5 baje kyon uthta hai?\nBanta: Neend aa jaati hai!",
    "Ek aadmi doctor ke paas gaya.\nAadmi: Doctor, main jo bhi khata hoon woh seedha nikal jaata hai!\nDoctor: Khaana khaate waqt muh band rakhein!",
    "Teacher: Ramu, sentence banao — 'I' se shuru karke.\nRamu: I is...\nTeacher: Galat! 'I am' hota hai.\nRamu: Theek hai. I am the ninth letter of alphabet.",
    "Pappu: Papa, aaj school mein teacher ne kaha ki main bahut hoshiyaar hoon!\nPapa: Sach mein? Unhone kya kaha?\nPappu: Zyada hoshiyaar mat bano!",
    "Ek aurat apne pati se: Tum roz raat ko sapne mein kisi aurat ka naam kyon lete ho?\nPati: Arre woh toh mein apni memory test karta hoon!",
    "Santa driving kar raha tha, police ne roka.\nPolice: License dikhao.\nSanta: Yeh lo.\nPolice: Yeh toh pizza box hai!\nSanta: Oh no! Maine pizza ghar pe chhod diya!",
    "Beta: Papa, main aaj school nahi jaunga.\nPapa: Kyun?\nBeta: Wahan sab mujhe ignore karte hain.\nPapa: Chalo jayenge. 44 saal ke principal ko bhi toh jaana padta hai!",
]

QUOTES = [
    "Karm karo, phal ki chinta mat karo. — Bhagavad Gita",
    "Jo hota hai, achhe ke liye hota hai.",
    "Mushkilein insaan ko mazboot banati hain.",
    "Sapne woh nahi jo sone mein aate hain — jo sone nahi dete. — A.P.J. Abdul Kalam",
    "Safalta ka koi shortcut nahi hota.",
    "Har din ek nayi shuruaat hai.",
    "Gir ke uthna hi asli jeet hai.",
    "Mehnat ka phal meetha hota hai.",
    "Apne aap par bharosa rakho.",
    "Seekhna kabhi band mat karo.",
    "Har pareshani ka hal hota hai — daro mat.",
    "Confidence hi sabse bada hathiyar hai.",
    "Aaj ka kaam aaj hi karo.",
    "Choti choti khushiyon mein badi khushi dhundo.",
]


class JokesSkill(Skill):

    @property
    def name(self) -> str:
        return "jokes_skill"

    def tell_joke(self) -> str:
        joke = random.choice(JOKES)
        return json.dumps({"status": "success", "joke": joke, "message": joke})

    def motivate(self) -> str:
        quote = random.choice(QUOTES)
        return json.dumps({"status": "success", "quote": quote,
                           "message": f"Aaj ka vichar: {quote}"})

    def get_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "tell_joke",
                    "description": "Tell a random Hindi joke. 'joke sunao', 'hasao mujhe'.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "motivate",
                    "description": "Give a motivational Hindi quote. 'motivate karo', 'quote do'.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            }
        ]

    def get_functions(self) -> Dict[str, Callable]:
        return {"tell_joke": self.tell_joke, "motivate": self.motivate}

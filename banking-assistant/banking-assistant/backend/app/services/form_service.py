import json
from pathlib import Path


class FormService:
    def __init__(self):
        forms_path = Path("app/data/forms_master.json")
        with open(forms_path, "r", encoding="utf-8") as f:
            self.forms = json.load(f)

    def detect_form(self, message: str):
        message = message.lower()
        for form_name, form_data in self.forms.items():
            for keyword in form_data["keywords"]:
                if keyword.lower() in message:
                    return form_name
        return None

    def get_step(self,form_name, step_index, language="en-IN"):

        if language == "ta-IN":
            steps = self.forms[form_name]["guide_ta"]
        else:
            steps = self.forms[form_name]["guide_en"]

        if step_index < len(steps):
            return steps[step_index]

        return None

form_service = FormService()

import os
from flask import Flask, render_template, request
from automation import run_automation

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

for folder in ["outputs", "logs", "screenshots"]:
    os.makedirs(os.path.join(BASE_DIR, folder), exist_ok=True)


@app.route("/", methods=["GET", "POST"])
def dashboard():

    result = None

    if request.method == "POST":

        data = {
            "username": request.form.get("username", "").strip(),
            "password": request.form.get("password", ""),
            "first_name": request.form.get("first_name", "").strip(),
            "middle_name": request.form.get("middle_name", "").strip(),
            "last_name": request.form.get("last_name", "").strip()
        }

        if not all([data["username"], data["password"],
                    data["first_name"], data["last_name"]]):

            result = {
                "status": "Failed",
                "message": "Please fill in all required fields.",
                "employee": None,
                "employees": []
            }

        else:
            result = run_automation(**data)

    return render_template("index.html", result=result)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)

from fastapi import FastAPI, File, HTTPException, UploadFile

from . import llm
from .diagnosis.skill_map import SCENARIOS, SKILLS
from .extraction.image_parser import extract, image_type
from .general import NotSupported
from .mathematics.parser import UnsupportedMath
from .schemas import DiagnoseRequest, ExtractedProblem, RespondRequest, Session
from .scope import BeyondClass10
from .session import respond, start, start_scenario

MAX_IMAGE_BYTES = 4 * 1024 * 1024

# No CORS: browsers reach this API through the web app's own /api path.
app = FastAPI(title="Adaptive maths tutor")


@app.get("/api/health")
def health():
    return {"status": "ok", "photo_reading": llm.configured()}


@app.get("/api/setup")
def setup():
    """Everything the web app needs when it opens."""
    return {
        "photo_reading": llm.configured(),
        "skills": {skill: info["name"] for skill, info in SKILLS.items()},
        "scenarios": [{"id": s["id"], "name": s["name"], "summary": s["summary"], "replies": s["replies"],
                       "session": start_scenario(s["id"])} for s in SCENARIOS],
    }


@app.post("/api/extract", response_model=ExtractedProblem)
def extract_photos(question: UploadFile = File(), attempt: UploadFile = File()):
    images = []
    for name, upload in (("question", question), ("working", attempt)):
        data = upload.file.read(MAX_IMAGE_BYTES + 1)
        if len(data) > MAX_IMAGE_BYTES:
            raise HTTPException(413, f"The {name} photo is larger than 4 MB.")
        if image_type(data) is None:
            raise HTTPException(415, f"The {name} photo must be a JPEG, PNG or WebP image.")
        images.append(data)
    try:
        return extract(*images)
    except llm.LLMUnavailable as error:
        raise HTTPException(503, f"{error} You can type the question and working instead.") from error


@app.post("/api/diagnose", response_model=Session)
def diagnose(request: DiagnoseRequest):
    if request.problem.needs_student_confirmation:
        raise HTTPException(409, "Confirm the question and working before they are checked.")
    try:
        return start(request.problem)
    except BeyondClass10 as error:
        raise HTTPException(422, f"This question is beyond Class 10: {error}. This tutor covers only the "
                            "Class 10 book.") from error
    except UnsupportedMath as error:
        raise HTTPException(422, f"The question can't be checked: {error}. Without an AI key, this server checks only "
                            "equations and expressions with a single variable.") from error
    except NotSupported as error:
        raise HTTPException(422, "This doesn't look like a Class 10 maths question. Check the question and try "
                            "again.") from error
    except llm.LLMUnavailable as error:
        raise HTTPException(503, f"{error} This question needs the AI checker.") from error
    except (KeyError, TypeError, ValueError) as error:
        raise HTTPException(503, "The AI checker gave an unusable answer. Try again.") from error


@app.post("/api/respond", response_model=Session)
def reply(request: RespondRequest):
    try:
        return respond(request.session, request.reply)
    except llm.LLMUnavailable as error:
        raise HTTPException(503, f"{error} Your reply was not lost, so you can send it again.") from error
    except (ValueError, KeyError, IndexError, StopIteration) as error:
        # The session comes from the client, so it may have been altered or be out of date.
        raise HTTPException(409, "This session can't continue. Start again with your question.") from error

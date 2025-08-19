from flask import Blueprint

lawyer_bp = Blueprint(
    "lawyer",
    __name__,
    template_folder="templates",
    static_folder="static",
    url_prefix="/lawyer"
)

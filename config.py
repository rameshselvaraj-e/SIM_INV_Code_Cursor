import os


class Config:
    """Base configuration for the DCIM Inventory app."""

    # Flask
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")

    # Database (MySQL via PyMySQL by default)
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "mysql+pymysql://dcim_user:strong_password@localhost/dcim_inventory",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # File uploads
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads", "servers")
    MAX_CONTENT_LENGTH = 4 * 1024 * 1024  # 4 MB
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}

    # Dashboard / reporting options
    WARRANTY_EXPIRY_DAYS = int(os.environ.get("WARRANTY_EXPIRY_DAYS", "30"))


config = Config()


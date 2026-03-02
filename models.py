from datetime import date

from flask_sqlalchemy import SQLAlchemy


db = SQLAlchemy()


class Vendor(db.Model):
    __tablename__ = "vendors"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(128), nullable=False)
    contact_person = db.Column(db.String(128))
    email = db.Column(db.String(120))
    phone = db.Column(db.String(50))
    address = db.Column(db.Text)
    notes = db.Column(db.Text)

    servers = db.relationship(
        "Server",
        back_populates="vendor",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __repr__(self) -> str:  # pragma: no cover - repr helper
        return f"<Vendor {self.name!r}>"


class Server(db.Model):
    __tablename__ = "servers"

    id = db.Column(db.Integer, primary_key=True)

    hostname = db.Column(db.String(128), nullable=False)
    ip_address = db.Column(db.String(45))
    server_type = db.Column(db.String(20), nullable=False)  # physical / virtual
    os = db.Column(db.String(64))
    cpu = db.Column(db.String(64))
    ram_gb = db.Column(db.Integer)
    storage_tb = db.Column(db.Float)
    rack_location = db.Column(db.String(64))
    status = db.Column(db.String(32))

    vendor_id = db.Column(
        db.Integer,
        db.ForeignKey("vendors.id", ondelete="SET NULL"),
        nullable=True,
    )
    purchase_date = db.Column(db.Date)
    warranty_start = db.Column(db.Date)
    warranty_end = db.Column(db.Date)
    support_level = db.Column(db.String(64))

    image_filename = db.Column(db.String(255))

    created_at = db.Column(db.DateTime, server_default=db.func.now())
    updated_at = db.Column(db.DateTime, server_default=db.func.now(), onupdate=db.func.now())

    vendor = db.relationship("Vendor", back_populates="servers")

    @property
    def is_warranty_expired(self) -> bool:
        if not self.warranty_end:
            return False
        return date.today() > self.warranty_end

    @property
    def warranty_days_remaining(self):
        if not self.warranty_end:
            return None
        return (self.warranty_end - date.today()).days

    def __repr__(self) -> str:  # pragma: no cover - repr helper
        return f"<Server {self.hostname!r}>"


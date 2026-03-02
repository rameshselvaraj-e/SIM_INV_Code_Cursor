import csv
import io
import os
from calendar import monthrange
from datetime import date, datetime, timedelta

from flask import (
    Flask,
    Response,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from sqlalchemy import func, or_
from werkzeug.utils import secure_filename

from config import Config
from models import Server, Vendor, db


def allowed_file(filename: str) -> bool:
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in Config.ALLOWED_IMAGE_EXTENSIONS


def save_image(file_storage, current_filename: str | None = None) -> str | None:
    """Save uploaded image to the configured upload folder and return the filename.

    If no new file is provided or the extension is not allowed, the current
    filename is returned unchanged.
    """
    if not file_storage or file_storage.filename == "":
        return current_filename

    filename = secure_filename(file_storage.filename)
    if not allowed_file(filename):
        flash("Unsupported image type. Allowed: png, jpg, jpeg, gif.", "danger")
        return current_filename

    base, ext = os.path.splitext(filename)
    timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S%f")
    unique_name = f"{base}_{timestamp}{ext}"

    upload_folder = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_folder, exist_ok=True)
    file_path = os.path.join(upload_folder, unique_name)
    file_storage.save(file_path)

    return unique_name


def create_app() -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)

    # Initialise extensions
    db.init_app(app)

    # Ensure upload folder exists
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    register_error_handlers(app)
    register_routes(app)

    with app.app_context():
        db.create_all()

    return app


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(404)
    def page_not_found(error):  # noqa: ANN001
        return render_template("404.html"), 404

    @app.errorhandler(500)
    def internal_error(error):  # noqa: ANN001
        return render_template("500.html"), 500


def parse_date(value: str | None):
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def parse_int(value: str | None):
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def parse_float(value: str | None):
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def register_routes(app: Flask) -> None:
    # Dashboard
    @app.route("/")
    def dashboard():
        total_servers = Server.query.count()

        type_counts = (
            db.session.query(Server.server_type, func.count(Server.id))
            .group_by(Server.server_type)
            .all()
        )
        type_map = {t: c for t, c in type_counts}
        physical_count = type_map.get("physical", 0)
        virtual_count = type_map.get("virtual", 0)

        vendor_counts = (
            db.session.query(Vendor.name, func.count(Server.id))
            .outerjoin(Server)
            .group_by(Vendor.id)
            .order_by(func.count(Server.id).desc(), Vendor.name)
            .all()
        )

        today = date.today()
        days = app.config.get("WARRANTY_EXPIRY_DAYS", Config.WARRANTY_EXPIRY_DAYS)
        cutoff = today + timedelta(days=days)
        expiring_servers = (
            Server.query.filter(
                Server.warranty_end.is_not(None),
                Server.warranty_end >= today,
                Server.warranty_end <= cutoff,
            )
            .order_by(Server.warranty_end.asc())
            .all()
        )

        vendors_with_active_servers = (
            db.session.query(func.count(func.distinct(Vendor.id)))
            .join(Server, Vendor.servers)
            .filter(Server.status == "active")
            .scalar()
        )

        return render_template(
            "dashboard.html",
            total_servers=total_servers,
            physical_count=physical_count,
            virtual_count=virtual_count,
            vendor_counts=vendor_counts,
            expiring_servers=expiring_servers,
            vendors_with_active_servers=vendors_with_active_servers,
            warranty_expiry_days=days,
        )

    # Vendors CRUD
    @app.route("/vendors")
    def list_vendors():
        search = request.args.get("q", "").strip()
        query = Vendor.query
        if search:
            like = f"%{search}%"
            query = query.filter(
                or_(
                    Vendor.name.ilike(like),
                    Vendor.contact_person.ilike(like),
                )
            )
        vendors = query.order_by(Vendor.name.asc()).all()
        return render_template("vendors_list.html", vendors=vendors, search=search)

    @app.route("/vendors/new", methods=["GET", "POST"])
    def create_vendor():
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            if not name:
                flash("Vendor name is required.", "danger")
                return render_template("vendor_form.html", vendor=None)

            vendor = Vendor(
                name=name,
                contact_person=request.form.get("contact_person") or None,
                email=request.form.get("email") or None,
                phone=request.form.get("phone") or None,
                address=request.form.get("address") or None,
                notes=request.form.get("notes") or None,
            )
            db.session.add(vendor)
            db.session.commit()
            flash("Vendor created successfully.", "success")
            return redirect(url_for("list_vendors"))

        return render_template("vendor_form.html", vendor=None)

    @app.route("/vendors/<int:vendor_id>/edit", methods=["GET", "POST"])
    def edit_vendor(vendor_id: int):
        vendor = Vendor.query.get_or_404(vendor_id)

        if request.method == "POST":
            name = request.form.get("name", "").strip()
            if not name:
                flash("Vendor name is required.", "danger")
                return render_template("vendor_form.html", vendor=vendor)

            vendor.name = name
            vendor.contact_person = request.form.get("contact_person") or None
            vendor.email = request.form.get("email") or None
            vendor.phone = request.form.get("phone") or None
            vendor.address = request.form.get("address") or None
            vendor.notes = request.form.get("notes") or None

            db.session.commit()
            flash("Vendor updated successfully.", "success")
            return redirect(url_for("list_vendors"))

        return render_template("vendor_form.html", vendor=vendor)

    @app.route("/vendors/<int:vendor_id>/delete", methods=["POST"])
    def delete_vendor(vendor_id: int):
        vendor = Vendor.query.get_or_404(vendor_id)
        db.session.delete(vendor)
        db.session.commit()
        flash("Vendor deleted.", "success")
        return redirect(url_for("list_vendors"))

    # Servers CRUD
    @app.route("/servers")
    def list_servers():
        hostname = request.args.get("hostname", "").strip()
        ip_address = request.args.get("ip_address", "").strip()
        server_type = request.args.get("type", "").strip()
        status = request.args.get("status", "").strip()
        vendor_id = request.args.get("vendor_id", "").strip()

        query = Server.query.outerjoin(Vendor)

        if hostname:
            query = query.filter(Server.hostname.ilike(f"%{hostname}%"))
        if ip_address:
            query = query.filter(Server.ip_address.ilike(f"%{ip_address}%"))
        if server_type:
            query = query.filter(Server.server_type == server_type)
        if status:
            query = query.filter(Server.status == status)
        if vendor_id:
            try:
                vid = int(vendor_id)
                query = query.filter(Server.vendor_id == vid)
            except ValueError:
                pass

        servers = query.order_by(Server.hostname.asc()).all()
        vendors = Vendor.query.order_by(Vendor.name.asc()).all()

        return render_template(
            "servers_list.html",
            servers=servers,
            vendors=vendors,
            filters={
                "hostname": hostname,
                "ip_address": ip_address,
                "type": server_type,
                "status": status,
                "vendor_id": vendor_id,
            },
        )

    @app.route("/servers/new", methods=["GET", "POST"])
    def create_server():
        vendors = Vendor.query.order_by(Vendor.name.asc()).all()

        if request.method == "POST":
            hostname = request.form.get("hostname", "").strip()
            server_type = request.form.get("server_type", "").strip()
            vendor_id_raw = request.form.get("vendor_id") or None

            if not hostname or not server_type:
                flash("Hostname and server type are required.", "danger")
                return render_template(
                    "server_form.html",
                    server=None,
                    vendors=vendors,
                )

            image_file = request.files.get("image")
            image_filename = save_image(image_file, None)

            server = Server(
                hostname=hostname,
                ip_address=request.form.get("ip_address") or None,
                server_type=server_type,
                os=request.form.get("os") or None,
                cpu=request.form.get("cpu") or None,
                ram_gb=parse_int(request.form.get("ram_gb")),
                storage_tb=parse_float(request.form.get("storage_tb")),
                rack_location=request.form.get("rack_location") or None,
                status=request.form.get("status") or None,
                vendor_id=parse_int(vendor_id_raw),
                purchase_date=parse_date(request.form.get("purchase_date")),
                warranty_start=parse_date(request.form.get("warranty_start")),
                warranty_end=parse_date(request.form.get("warranty_end")),
                support_level=request.form.get("support_level") or None,
                image_filename=image_filename,
            )
            db.session.add(server)
            db.session.commit()
            flash("Server created successfully.", "success")
            return redirect(url_for("list_servers"))

        return render_template("server_form.html", server=None, vendors=vendors)

    @app.route("/servers/<int:server_id>")
    def server_detail(server_id: int):
        server = Server.query.get_or_404(server_id)
        return render_template("server_detail.html", server=server)

    @app.route("/servers/<int:server_id>/edit", methods=["GET", "POST"])
    def edit_server(server_id: int):
        server = Server.query.get_or_404(server_id)
        vendors = Vendor.query.order_by(Vendor.name.asc()).all()

        if request.method == "POST":
            hostname = request.form.get("hostname", "").strip()
            server_type = request.form.get("server_type", "").strip()
            vendor_id_raw = request.form.get("vendor_id") or None

            if not hostname or not server_type:
                flash("Hostname and server type are required.", "danger")
                return render_template(
                    "server_form.html",
                    server=server,
                    vendors=vendors,
                )

            image_file = request.files.get("image")
            server.image_filename = save_image(image_file, server.image_filename)

            server.hostname = hostname
            server.ip_address = request.form.get("ip_address") or None
            server.server_type = server_type
            server.os = request.form.get("os") or None
            server.cpu = request.form.get("cpu") or None
            server.ram_gb = parse_int(request.form.get("ram_gb"))
            server.storage_tb = parse_float(request.form.get("storage_tb"))
            server.rack_location = request.form.get("rack_location") or None
            server.status = request.form.get("status") or None
            server.vendor_id = parse_int(vendor_id_raw)
            server.purchase_date = parse_date(request.form.get("purchase_date"))
            server.warranty_start = parse_date(request.form.get("warranty_start"))
            server.warranty_end = parse_date(request.form.get("warranty_end"))
            server.support_level = request.form.get("support_level") or None

            db.session.commit()
            flash("Server updated successfully.", "success")
            return redirect(url_for("server_detail", server_id=server.id))

        return render_template("server_form.html", server=server, vendors=vendors)

    @app.route("/servers/<int:server_id>/delete", methods=["POST"])
    def delete_server(server_id: int):
        server = Server.query.get_or_404(server_id)
        db.session.delete(server)
        db.session.commit()
        flash("Server deleted.", "success")
        return redirect(url_for("list_servers"))

    # Monthly report
    @app.route("/reports/monthly")
    def monthly_report_form():
        today = date.today()
        current_year = today.year
        years = list(range(current_year - 5, current_year + 1))
        months = list(range(1, 13))

        return render_template(
            "monthly_report.html",
            years=years,
            months=months,
            selected_year=request.args.get("year", type=int) or current_year,
            selected_month=request.args.get("month", type=int) or today.month,
        )

    @app.route("/reports/monthly/download")
    def monthly_report_download():
        year = request.args.get("year", type=int)
        month = request.args.get("month", type=int)

        if not year or not month:
            flash("Year and month are required for the report.", "danger")
            return redirect(url_for("monthly_report_form"))

        start_date = date(year, month, 1)
        last_day = monthrange(year, month)[1]
        end_date = date(year, month, last_day)

        # Report is based on purchase_date; adjust if you prefer created_at.
        servers = (
            Server.query.filter(
                Server.purchase_date.is_not(None),
                Server.purchase_date >= start_date,
                Server.purchase_date <= end_date,
            )
            .order_by(Server.hostname.asc())
            .all()
        )

        output = io.StringIO()
        writer = csv.writer(output)

        writer.writerow(
            [
                "Hostname",
                "IP Address",
                "Type",
                "Vendor",
                "OS",
                "CPU",
                "RAM (GB)",
                "Storage (TB)",
                "Rack Location",
                "Status",
                "Purchase Date",
                "Warranty End",
                "Support Level",
            ]
        )

        for s in servers:
            writer.writerow(
                [
                    s.hostname,
                    s.ip_address or "",
                    s.server_type,
                    s.vendor.name if s.vendor else "",
                    s.os or "",
                    s.cpu or "",
                    s.ram_gb or "",
                    s.storage_tb or "",
                    s.rack_location or "",
                    s.status or "",
                    s.purchase_date.isoformat() if s.purchase_date else "",
                    s.warranty_end.isoformat() if s.warranty_end else "",
                    s.support_level or "",
                ]
            )

        # Optional: summary row
        writer.writerow([])
        writer.writerow(["Total servers", len(servers)])

        csv_data = output.getvalue()
        filename = f"dcim_report_{year}_{month:02d}.csv"

        return Response(
            csv_data,
            mimetype="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)


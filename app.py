# ==========================================================
# TRANSACTION-BASED LEDGER AND BALANCE SYSTEM
# MAIN FLASK APPLICATION
# ==========================================================

from flask import Flask, render_template, request, jsonify
from engine1_db.db_connection import get_db_connection
from engine3_interface.transaction_service import create_transaction

from pathlib import Path
from decimal import Decimal, InvalidOperation
import re


# ==========================================================
# 1. FLASK CONFIGURATION
# ==========================================================

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR.parent / "frontend"

app = Flask(
    __name__,
    template_folder=str(FRONTEND_DIR / "templates"),
    static_folder=str(FRONTEND_DIR / "static"),
    static_url_path="/static"
)

app.config["JSON_SORT_KEYS"] = False


# ==========================================================
# 2. DATABASE HELPER
# ENGINE 1
# ==========================================================

def execute_query(query, values=None, fetch=False, commit=False):

    connection = get_db_connection()

    if connection is None:
        raise ConnectionError("Unable to connect to database.")

    cursor = None

    try:

        cursor = connection.cursor(dictionary=True)
        cursor.execute(query, values or ())

        result = cursor.fetchall() if fetch else cursor.lastrowid

        if commit:
            connection.commit()

        return result

    except Exception:

        connection.rollback()
        raise

    finally:

        if cursor is not None:
            cursor.close()

        connection.close()


# ==========================================================
# 3. COMMON RESPONSE HELPERS
# ==========================================================

def error_response(message, status_code=400):

    return jsonify({
        "success": False,
        "message": message
    }), status_code


def database_error_response(error, operation):

    app.logger.exception("%s failed.", operation)

    if getattr(error, "errno", None) == 1062:

        return error_response(
            "A record with this unique value already exists.",
            409
        )

    return error_response(
        "Unable to complete the database operation.",
        500
    )


def get_request_data():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return None

    return data


# ==========================================================
# 4. HOME PAGE
# ==========================================================

@app.route("/")
def home():

    return render_template("index.html")


# ==========================================================
# 5. DATABASE HEALTH CHECK
# ==========================================================

@app.route("/api/health", methods=["GET"])
def health_check():

    try:

        execute_query(
            "SELECT 1 AS connection_status",
            fetch=True
        )

        return jsonify({
            "success": True,
            "message": "Flask and MySQL are connected."
        }), 200

    except Exception:

        app.logger.exception("Database health check failed.")

        return error_response(
            "Database connection failed.",
            500
        )


# ==========================================================
# 6. VEHICLE MANAGEMENT
# ENGINE 1
# ==========================================================

@app.route("/api/vehicles", methods=["GET"])
def get_vehicles():

    try:

        search = request.args.get("search", "").strip()

        query = """
            SELECT
                vehicle_id,
                registration_number,
                model,
                rental_price
            FROM vehicle_table
        """

        values = ()

        if search:

            query += """
                WHERE registration_number LIKE %s
                   OR model LIKE %s
                   OR CAST(vehicle_id AS CHAR) LIKE %s
            """

            search_value = f"%{search}%"

            values = (
                search_value,
                search_value,
                search_value
            )

        query += " ORDER BY vehicle_id"

        vehicles = execute_query(
            query,
            values,
            fetch=True
        )

        return jsonify({
            "success": True,
            "vehicles": vehicles
        }), 200

    except Exception as error:

        return database_error_response(
            error,
            "Vehicle retrieval"
        )


@app.route("/api/vehicles", methods=["POST"])
def add_vehicle():

    data = get_request_data()

    if data is None:
        return error_response("Invalid request data.")

    registration_number = data.get("registration_number")
    model = data.get("model")
    rental_price = data.get("rental_price")

    if not isinstance(registration_number, str) or not registration_number.strip():
        return error_response("Registration number is required.")

    if not isinstance(model, str) or not model.strip():
        return error_response("Vehicle model is required.")

    registration_number = registration_number.strip().upper()
    model = model.strip()

    if len(registration_number) > 20 or len(model) > 100:
        return error_response("Vehicle details exceed permitted length.")

    try:

        price = Decimal(str(rental_price))

        if (
            not price.is_finite()
            or price < 0
            or price >= Decimal("100000000")
            or price.as_tuple().exponent < -2
        ):
            raise InvalidOperation

    except (InvalidOperation, TypeError, ValueError):

        return error_response(
            "Enter a valid non-negative rental price with at most two decimal places."
        )

    try:

        vehicle_id = execute_query(
            """
            INSERT INTO vehicle_table
            (
                registration_number,
                model,
                rental_price
            )
            VALUES (%s, %s, %s)
            """,
            (
                registration_number,
                model,
                price
            ),
            commit=True
        )

        return jsonify({
            "success": True,
            "message": "Vehicle added successfully.",
            "vehicle_id": vehicle_id
        }), 201

    except Exception as error:

        return database_error_response(
            error,
            "Vehicle insertion"
        )


@app.route("/api/vehicles/<int:vehicle_id>", methods=["PUT"])
def update_vehicle(vehicle_id):

    data = get_request_data()

    if data is None:
        return error_response("Invalid request data.")

    registration_number = data.get("registration_number")
    model = data.get("model")
    rental_price = data.get("rental_price")

    if not isinstance(registration_number, str) or not registration_number.strip():
        return error_response("Registration number is required.")

    if not isinstance(model, str) or not model.strip():
        return error_response("Vehicle model is required.")

    registration_number = registration_number.strip().upper()
    model = model.strip()

    if len(registration_number) > 20 or len(model) > 100:
        return error_response("Vehicle details exceed permitted length.")

    try:

        price = Decimal(str(rental_price))

        if (
            not price.is_finite()
            or price < 0
            or price >= Decimal("100000000")
            or price.as_tuple().exponent < -2
        ):
            raise InvalidOperation

    except (InvalidOperation, TypeError, ValueError):

        return error_response("Enter a valid rental price.")

    try:

        existing = execute_query(
            """
            SELECT vehicle_id
            FROM vehicle_table
            WHERE vehicle_id = %s
            """,
            (vehicle_id,),
            fetch=True
        )

        if not existing:
            return error_response("Vehicle not found.", 404)

        execute_query(
            """
            UPDATE vehicle_table
            SET registration_number = %s,
                model = %s,
                rental_price = %s
            WHERE vehicle_id = %s
            """,
            (
                registration_number,
                model,
                price,
                vehicle_id
            ),
            commit=True
        )

        return jsonify({
            "success": True,
            "message": "Vehicle updated successfully."
        }), 200

    except Exception as error:

        return database_error_response(
            error,
            "Vehicle update"
        )


# ==========================================================
# 7. CUSTOMER MANAGEMENT
# ENGINE 1
# ==========================================================

@app.route("/api/customers", methods=["GET"])
def get_customers():

    try:

        search = request.args.get("search", "").strip()

        query = """
            SELECT
                customer_id,
                customer_name,
                phone_number
            FROM customer_table
        """

        values = ()

        if search:

            query += """
                WHERE customer_name LIKE %s
                   OR phone_number LIKE %s
                   OR CAST(customer_id AS CHAR) LIKE %s
            """

            search_value = f"%{search}%"

            values = (
                search_value,
                search_value,
                search_value
            )

        query += " ORDER BY customer_id"

        customers = execute_query(
            query,
            values,
            fetch=True
        )

        return jsonify({
            "success": True,
            "customers": customers
        }), 200

    except Exception as error:

        return database_error_response(
            error,
            "Customer retrieval"
        )


@app.route("/api/customers", methods=["POST"])
def add_customer():

    data = get_request_data()

    if data is None:
        return error_response("Invalid request data.")

    customer_name = data.get("customer_name")
    phone_number = data.get("phone_number")

    if not isinstance(customer_name, str) or not customer_name.strip():
        return error_response("Customer name is required.")

    if not isinstance(phone_number, str):
        return error_response("Phone number is required.")

    customer_name = customer_name.strip()
    phone_number = phone_number.strip()

    if len(customer_name) > 100:
        return error_response("Customer name cannot exceed 100 characters.")

    if not re.fullmatch(r"[0-9]{7,15}", phone_number):
        return error_response(
            "Enter a valid phone number containing 7 to 15 digits."
        )

    try:

        customer_id = execute_query(
            """
            INSERT INTO customer_table
            (
                customer_name,
                phone_number
            )
            VALUES (%s, %s)
            """,
            (
                customer_name,
                phone_number
            ),
            commit=True
        )

        return jsonify({
            "success": True,
            "message": "Customer added successfully.",
            "customer_id": customer_id
        }), 201

    except Exception as error:

        return database_error_response(
            error,
            "Customer insertion"
        )


@app.route("/api/customers/<int:customer_id>", methods=["PUT"])
def update_customer(customer_id):

    data = get_request_data()

    if data is None:
        return error_response("Invalid request data.")

    customer_name = data.get("customer_name")
    phone_number = data.get("phone_number")

    if not isinstance(customer_name, str) or not customer_name.strip():
        return error_response("Customer name is required.")

    if not isinstance(phone_number, str):
        return error_response("Phone number is required.")

    customer_name = customer_name.strip()
    phone_number = phone_number.strip()

    if len(customer_name) > 100:
        return error_response("Customer name cannot exceed 100 characters.")

    if not re.fullmatch(r"[0-9]{7,15}", phone_number):
        return error_response("Enter a valid phone number.")

    try:

        existing = execute_query(
            """
            SELECT customer_id
            FROM customer_table
            WHERE customer_id = %s
            """,
            (customer_id,),
            fetch=True
        )

        if not existing:
            return error_response("Customer not found.", 404)

        execute_query(
            """
            UPDATE customer_table
            SET customer_name = %s,
                phone_number = %s
            WHERE customer_id = %s
            """,
            (
                customer_name,
                phone_number,
                customer_id
            ),
            commit=True
        )

        return jsonify({
            "success": True,
            "message": "Customer updated successfully."
        }), 200

    except Exception as error:

        return database_error_response(
            error,
            "Customer update"
        )


# ==========================================================
# 8. TRANSACTION HISTORY
# ENGINE 1
# ==========================================================

@app.route("/api/transactions", methods=["GET"])
def get_transactions():

    try:

        query = """
            SELECT
                transaction_id,
                vehicle_id,
                customer_id,
                transaction_type,
                transaction_date,
                related_transaction_id,
                description
            FROM ledger_transaction_table
            WHERE 1 = 1
        """

        values = []

        vehicle_id = request.args.get("vehicle_id")
        transaction_id = request.args.get("transaction_id")
        transaction_type = request.args.get("transaction_type")
        transaction_date = request.args.get("date")

        if vehicle_id:

            if not vehicle_id.isdigit():
                return error_response("Invalid vehicle ID.")

            query += " AND vehicle_id = %s"
            values.append(int(vehicle_id))

        if transaction_id:

            if not transaction_id.isdigit():
                return error_response("Invalid transaction ID.")

            query += " AND transaction_id = %s"
            values.append(int(transaction_id))

        if transaction_type:

            transaction_type = transaction_type.upper()

            if transaction_type not in ("RENTAL", "RETURN"):
                return error_response("Invalid transaction type.")

            query += " AND transaction_type = %s"
            values.append(transaction_type)

        if transaction_date:

            query += " AND DATE(transaction_date) = %s"
            values.append(transaction_date)

        query += """
            ORDER BY transaction_date DESC, transaction_id DESC
        """

        transactions = execute_query(
            query,
            tuple(values),
            fetch=True
        )

        return jsonify({
            "success": True,
            "transactions": transactions
        }), 200

    except Exception as error:

        return database_error_response(
            error,
            "Transaction retrieval"
        )


# ==========================================================
# 9. VEHICLE AVAILABILITY REPORT
# DETAILED VEHICLE-WISE INFORMATION
# ==========================================================

@app.route("/api/availability", methods=["GET"])
def get_availability():

    try:

        vehicles = execute_query(
            """
            SELECT

                v.vehicle_id,
                v.registration_number,
                v.model,
                v.rental_price,

                CASE
                    WHEN active_rental.transaction_id IS NOT NULL
                    THEN 'RENTED'
                    ELSE 'AVAILABLE'
                END AS availability,

                active_rental.customer_id,

                c.customer_name,

                active_rental.transaction_id
                    AS rental_transaction_id,

                active_rental.transaction_date
                    AS rental_date,

                DATEDIFF(
                    CURDATE(),
                    DATE(active_rental.transaction_date)
                ) AS days_rented

            FROM vehicle_table v

            LEFT JOIN ledger_transaction_table active_rental

                ON active_rental.transaction_id = (

                    SELECT r.transaction_id

                    FROM ledger_transaction_table r

                    WHERE r.vehicle_id = v.vehicle_id

                      AND r.transaction_type = 'RENTAL'

                      AND NOT EXISTS (

                          SELECT 1

                          FROM ledger_transaction_table ret

                          WHERE ret.related_transaction_id =
                                r.transaction_id

                            AND ret.transaction_type = 'RETURN'
                      )

                    ORDER BY
                        r.transaction_date DESC,
                        r.transaction_id DESC

                    LIMIT 1
                )

            LEFT JOIN customer_table c

                ON c.customer_id = active_rental.customer_id

            ORDER BY v.vehicle_id
            """,
            fetch=True
        )

        return jsonify({
            "success": True,
            "vehicles": vehicles
        }), 200

    except Exception as error:

        return database_error_response(
            error,
            "Detailed vehicle availability retrieval"
        )


# ==========================================================
# 10. DASHBOARD SUMMARY
# ==========================================================

@app.route("/api/dashboard", methods=["GET"])
def get_dashboard():

    try:

        summary = execute_query(
            """
            SELECT

                (SELECT COUNT(*)
                 FROM vehicle_table)
                    AS total_vehicles,

                (SELECT COUNT(*)
                 FROM customer_table)
                    AS total_customers,

                (SELECT COUNT(*)
                 FROM vehicle_table v

                 WHERE NOT EXISTS (

                     SELECT 1

                     FROM ledger_transaction_table r

                     WHERE r.vehicle_id = v.vehicle_id
                       AND r.transaction_type = 'RENTAL'

                       AND NOT EXISTS (

                           SELECT 1

                           FROM ledger_transaction_table ret

                           WHERE ret.related_transaction_id =
                                 r.transaction_id

                             AND ret.transaction_type = 'RETURN'
                       )
                 ))
                    AS available_vehicles,

                (SELECT COUNT(*)
                 FROM vehicle_table v

                 WHERE EXISTS (

                     SELECT 1

                     FROM ledger_transaction_table r

                     WHERE r.vehicle_id = v.vehicle_id
                       AND r.transaction_type = 'RENTAL'

                       AND NOT EXISTS (

                           SELECT 1

                           FROM ledger_transaction_table ret

                           WHERE ret.related_transaction_id =
                                 r.transaction_id

                             AND ret.transaction_type = 'RETURN'
                       )
                 ))
                    AS active_rentals
            """,
            fetch=True
        )

        return jsonify({
            "success": True,
            "summary": summary[0]
        }), 200

    except Exception as error:

        return database_error_response(
            error,
            "Dashboard loading"
        )


# ==========================================================
# 11. CREATE RENTAL TRANSACTION
# ENGINE 3 -> ENGINE 2 -> ENGINE 1
# ==========================================================

@app.route("/api/rentals", methods=["POST"])
def create_rental():

    data = get_request_data()

    if data is None:
        return error_response("Invalid request data.")

    rental_data = {
        "vehicle_id": data.get("vehicle_id"),
        "customer_id": data.get("customer_id"),
        "transaction_type": "RENTAL",
        "transaction_date": data.get("transaction_date"),
        "related_transaction_id": None,
        "description": data.get("description")
    }

    try:

        result = create_transaction(rental_data)

        if not result.get("success"):
            return jsonify(result), 400

        return jsonify(result), 201

    except Exception:

        app.logger.exception("Rental transaction failed.")

        return error_response(
            "Unable to process rental transaction.",
            500
        )


# ==========================================================
# 12. CREATE RETURN TRANSACTION
# ENGINE 3 -> ENGINE 2 -> ENGINE 1
# ==========================================================

@app.route("/api/returns", methods=["POST"])
def create_return():

    data = get_request_data()

    if data is None:
        return error_response("Invalid request data.")

    return_data = {
        "vehicle_id": data.get("vehicle_id"),
        "customer_id": data.get("customer_id"),
        "transaction_type": "RETURN",
        "transaction_date": data.get("transaction_date"),
        "related_transaction_id": data.get("related_transaction_id"),
        "description": data.get("description")
    }

    try:

        result = create_transaction(return_data)

        if not result.get("success"):
            return jsonify(result), 400

        return jsonify(result), 201

    except Exception:

        app.logger.exception("Return transaction failed.")

        return error_response(
            "Unable to process return transaction.",
            500
        )


# ==========================================================
# 13. REPORT SUMMARY
# ==========================================================

@app.route("/api/reports", methods=["GET"])
def get_reports():

    try:

        result = execute_query(
            """
            SELECT

                SUM(
                    CASE
                        WHEN transaction_type = 'RENTAL'
                        THEN 1 ELSE 0
                    END
                ) AS total_rentals,

                SUM(
                    CASE
                        WHEN transaction_type = 'RETURN'
                        THEN 1 ELSE 0
                    END
                ) AS total_returns

            FROM ledger_transaction_table
            """,
            fetch=True
        )

        availability_data = execute_query(
            """
            SELECT

                SUM(
                    CASE
                        WHEN availability = 'AVAILABLE'
                        THEN 1 ELSE 0
                    END
                ) AS available_vehicles,

                SUM(
                    CASE
                        WHEN availability = 'RENTED'
                        THEN 1 ELSE 0
                    END
                ) AS rented_vehicles

            FROM (

                SELECT

                    CASE
                        WHEN EXISTS (

                            SELECT 1

                            FROM ledger_transaction_table r

                            WHERE r.vehicle_id = v.vehicle_id
                              AND r.transaction_type = 'RENTAL'

                              AND NOT EXISTS (

                                  SELECT 1

                                  FROM ledger_transaction_table ret

                                  WHERE ret.related_transaction_id =
                                        r.transaction_id

                                    AND ret.transaction_type = 'RETURN'
                              )
                        )

                        THEN 'RENTED'
                        ELSE 'AVAILABLE'

                    END AS availability

                FROM vehicle_table v

            ) AS status_data
            """,
            fetch=True
        )

        transaction_summary = result[0]
        vehicle_summary = availability_data[0]

        return jsonify({
            "success": True,
            "reports": {
                "total_rentals": transaction_summary["total_rentals"] or 0,
                "total_returns": transaction_summary["total_returns"] or 0,
                "available_vehicles": vehicle_summary["available_vehicles"] or 0,
                "rented_vehicles": vehicle_summary["rented_vehicles"] or 0
            }
        }), 200

    except Exception as error:

        return database_error_response(
            error,
            "Report generation"
        )


# ==========================================================
# 14. APPLICATION START
# ==========================================================

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
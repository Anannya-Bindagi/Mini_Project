# ==========================================================
# TRANSACTION-BASED LEDGER AND BALANCE SYSTEM
# ENGINE 3 - TRANSACTION SERVICE
# ==========================================================

from datetime import datetime
from decimal import Decimal

from engine1_db.db_connection import get_db_connection

from engine2_logic.transaction_core import (
    process_transaction,
    validate_transaction_history,
    convert_to_datetime
)

from engine2_logic.domain_config.vehicle_config import VEHICLE_CONFIG


# ==========================================================
# 1. INPUT VALIDATION
# ==========================================================

def validate_input(transaction):

    if not isinstance(transaction, dict):
        return False, "Invalid transaction details."

    vehicle_id = transaction.get("vehicle_id")
    customer_id = transaction.get("customer_id")
    transaction_type = transaction.get("transaction_type")
    transaction_date = transaction.get("transaction_date")
    reference_id = transaction.get("related_transaction_id")
    description = transaction.get("description")

    # Validate vehicle ID
    if (
        isinstance(vehicle_id, bool)
        or not isinstance(vehicle_id, int)
        or vehicle_id <= 0
    ):
        return False, "Invalid vehicle ID."

    # Validate customer ID
    if (
        isinstance(customer_id, bool)
        or not isinstance(customer_id, int)
        or customer_id <= 0
    ):
        return False, "Invalid customer ID."

    # Validate transaction type
    if transaction_type not in ("RENTAL", "RETURN"):
        return False, "Invalid transaction type."

    # Validate transaction date
    if convert_to_datetime(transaction_date) is None:
        return False, "Invalid transaction date."

    # Validate return reference
    if transaction_type == "RENTAL" and reference_id is not None:
        return False, "Rental cannot contain a return reference."

    if transaction_type == "RETURN":

        if (
            isinstance(reference_id, bool)
            or not isinstance(reference_id, int)
            or reference_id <= 0
        ):
            return False, "A valid original rental reference is required."

    # Validate description
    if description is not None and not isinstance(description, str):
        return False, "Invalid transaction description."

    return True, "Input is valid."


# ==========================================================
# 2. CREATE RENTAL OR RETURN TRANSACTION
# ==========================================================

def create_transaction(transaction):

    is_valid, message = validate_input(transaction)

    if not is_valid:
        return {
            "success": False,
            "message": message
        }

    connection = None
    cursor = None

    try:

        # --------------------------------------------------
        # STEP 1: DATABASE CONNECTION
        # --------------------------------------------------

        connection = get_db_connection()

        if connection is None:
            raise ConnectionError("Database connection failed.")

        connection.start_transaction()

        cursor = connection.cursor(dictionary=True)

        vehicle_id = transaction["vehicle_id"]
        customer_id = transaction["customer_id"]

        # --------------------------------------------------
        # STEP 2: LOCK VEHICLE RECORD
        # --------------------------------------------------

        cursor.execute(
            """
            SELECT vehicle_id
            FROM vehicle_table
            WHERE vehicle_id = %s
            FOR UPDATE
            """,
            (vehicle_id,)
        )

        vehicle = cursor.fetchone()

        if vehicle is None:

            connection.rollback()

            return {
                "success": False,
                "message": "Selected vehicle does not exist."
            }

        # --------------------------------------------------
        # STEP 3: CHECK CUSTOMER
        # --------------------------------------------------

        cursor.execute(
            """
            SELECT customer_id
            FROM customer_table
            WHERE customer_id = %s
            """,
            (customer_id,)
        )

        customer = cursor.fetchone()

        if customer is None:

            connection.rollback()

            return {
                "success": False,
                "message": "Selected customer does not exist."
            }

        # --------------------------------------------------
        # STEP 4: GET TRANSACTION HISTORY
        # --------------------------------------------------

        cursor.execute(
            """
            SELECT
                transaction_id,
                vehicle_id,
                customer_id,
                transaction_type,
                transaction_date,
                related_transaction_id
            FROM ledger_transaction_table
            WHERE vehicle_id = %s
            ORDER BY transaction_date ASC, transaction_id ASC
            """,
            (vehicle_id,)
        )

        history = cursor.fetchall()

        # --------------------------------------------------
        # STEP 5: VALIDATE EXISTING HISTORY
        # --------------------------------------------------

        history_valid, history_message, current_status, active_rental = (
            validate_transaction_history(
                history,
                VEHICLE_CONFIG,
                vehicle_id
            )
        )

        if not history_valid:

            connection.rollback()

            return {
                "success": False,
                "message": history_message
            }

        # --------------------------------------------------
        # STEP 6: PREPARE NEW TRANSACTION
        # --------------------------------------------------

        new_transaction = {
            "vehicle_id": vehicle_id,
            "customer_id": customer_id,
            "transaction_type": transaction["transaction_type"],
            "transaction_date": convert_to_datetime(
                transaction["transaction_date"]
            ),
            "related_transaction_id": transaction.get(
                "related_transaction_id"
            )
        }

        # --------------------------------------------------
        # STEP 7: ENGINE 2 VALIDATION
        # --------------------------------------------------

        result = process_transaction(
            transaction=new_transaction,
            current_status=current_status,
            domain_config=VEHICLE_CONFIG,
            transaction_history=history,
            resource_exists=True,
            customer_exists=True
        )

        if not result["success"]:

            connection.rollback()

            return result

        # --------------------------------------------------
        # STEP 8: INSERT VALID TRANSACTION
        # --------------------------------------------------

        cursor.execute(
            """
            INSERT INTO ledger_transaction_table
            (
                vehicle_id,
                customer_id,
                transaction_type,
                transaction_date,
                related_transaction_id,
                description
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                vehicle_id,
                customer_id,
                transaction["transaction_type"],
                new_transaction["transaction_date"],
                transaction.get("related_transaction_id"),
                transaction.get("description")
            )
        )

        transaction_id = cursor.lastrowid

        # --------------------------------------------------
        # STEP 9: COMMIT
        # --------------------------------------------------

        connection.commit()

        return {
            "success": True,
            "message": "Transaction recorded successfully.",
            "transaction_id": transaction_id,
            "new_status": result["new_status"]
        }

    except Exception:

        if connection is not None:
            connection.rollback()

        raise

    finally:

        if cursor is not None:
            cursor.close()

        if connection is not None:
            connection.close()
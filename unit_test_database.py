import unittest
import mysql.connector
from mysql.connector import Error


# ==========================================================
# DATABASE CONFIGURATION
# ==========================================================

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",       # Enter your MySQL password
    "database": "transaction_ledger_db"
}


# ==========================================================
# DATABASE UNIT TEST CLASS
# ==========================================================

class TestTransactionLedger(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        """
        Connect to MySQL before running the test cases.
        """

        try:
            cls.connection = mysql.connector.connect(**DB_CONFIG)

            if cls.connection.is_connected():
                cls.cursor = cls.connection.cursor(dictionary=True)

                print("\n==============================================")
                print("   TRANSACTION LEDGER - UNIT TESTING")
                print("==============================================")

        except Error as e:
            raise Exception(f"Database connection failed: {e}")

    @classmethod
    def tearDownClass(cls):
        """
        Close database connection after all tests.
        """

        cls.cursor.close()
        cls.connection.close()

    # ======================================================
    # TEST CASE 1
    # ======================================================

    def test_01_vehicle_table_exists(self):

        self.cursor.execute("""
            SHOW TABLES LIKE 'VEHICLE_TABLE'
        """)

        result = self.cursor.fetchone()

        self.assertIsNotNone(
            result,
            "VEHICLE_TABLE does not exist"
        )

    # ======================================================
    # TEST CASE 2
    # ======================================================

    def test_02_customer_table_exists(self):

        self.cursor.execute("""
            SHOW TABLES LIKE 'CUSTOMER_TABLE'
        """)

        result = self.cursor.fetchone()

        self.assertIsNotNone(
            result,
            "CUSTOMER_TABLE does not exist"
        )

    # ======================================================
    # TEST CASE 3
    # ======================================================

    def test_03_ledger_table_exists(self):

        self.cursor.execute("""
            SHOW TABLES LIKE 'LEDGER_TRANSACTION_TABLE'
        """)

        result = self.cursor.fetchone()

        self.assertIsNotNone(
            result,
            "LEDGER_TRANSACTION_TABLE does not exist"
        )

    # ======================================================
    # TEST CASE 4
    # ======================================================

    def test_04_vehicle_records_exist(self):

        self.cursor.execute("""
            SELECT COUNT(*) AS count
            FROM VEHICLE_TABLE
        """)

        result = self.cursor.fetchone()

        self.assertGreater(
            result["count"],
            0,
            "Vehicle table contains no records"
        )

    # ======================================================
    # TEST CASE 5
    # ======================================================

    def test_05_customer_records_exist(self):

        self.cursor.execute("""
            SELECT COUNT(*) AS count
            FROM CUSTOMER_TABLE
        """)

        result = self.cursor.fetchone()

        self.assertGreater(
            result["count"],
            0,
            "Customer table contains no records"
        )

    # ======================================================
    # TEST CASE 6
    # ======================================================

    def test_06_vehicle_registration_not_null(self):

        self.cursor.execute("""
            SELECT COUNT(*) AS count
            FROM VEHICLE_TABLE
            WHERE registration_number IS NULL
        """)

        result = self.cursor.fetchone()

        self.assertEqual(
            result["count"],
            0,
            "Vehicle registration contains NULL values"
        )

    # ======================================================
    # TEST CASE 7
    # ======================================================

    def test_07_vehicle_registration_unique(self):

        self.cursor.execute("""
            SELECT registration_number
            FROM VEHICLE_TABLE
            GROUP BY registration_number
            HAVING COUNT(*) > 1
        """)

        duplicates = self.cursor.fetchall()

        self.assertEqual(
            len(duplicates),
            0,
            "Duplicate vehicle registration numbers found"
        )

    # ======================================================
    # TEST CASE 8
    # ======================================================

    def test_08_valid_transaction_type(self):

        self.cursor.execute("""
            SELECT transaction_type
            FROM LEDGER_TRANSACTION_TABLE
            WHERE transaction_type NOT IN ('RENTAL', 'RETURN')
        """)

        invalid_transactions = self.cursor.fetchall()

        self.assertEqual(
            len(invalid_transactions),
            0,
            "Invalid transaction type found"
        )

    # ======================================================
    # TEST CASE 9
    # ======================================================

    def test_09_transaction_date_not_null(self):

        self.cursor.execute("""
            SELECT COUNT(*) AS count
            FROM LEDGER_TRANSACTION_TABLE
            WHERE transaction_date IS NULL
        """)

        result = self.cursor.fetchone()

        self.assertEqual(
            result["count"],
            0,
            "Transaction date contains NULL values"
        )

    # ======================================================
    # TEST CASE 10
    # ======================================================

    def test_10_rental_has_no_related_transaction(self):

        self.cursor.execute("""
            SELECT COUNT(*) AS count
            FROM LEDGER_TRANSACTION_TABLE
            WHERE transaction_type = 'RENTAL'
            AND related_transaction_id IS NOT NULL
        """)

        result = self.cursor.fetchone()

        self.assertEqual(
            result["count"],
            0,
            "Rental should not have related_transaction_id"
        )

    # ======================================================
    # TEST CASE 11
    # ======================================================

    def test_11_return_has_related_transaction(self):

        self.cursor.execute("""
            SELECT COUNT(*) AS count
            FROM LEDGER_TRANSACTION_TABLE
            WHERE transaction_type = 'RETURN'
            AND related_transaction_id IS NULL
        """)

        result = self.cursor.fetchone()

        self.assertEqual(
            result["count"],
            0,
            "Return transaction must reference a rental"
        )

    # ======================================================
    # TEST CASE 12
    # ======================================================

    def test_12_vehicle_foreign_key_integrity(self):

        self.cursor.execute("""
            SELECT t.transaction_id
            FROM LEDGER_TRANSACTION_TABLE t
            LEFT JOIN VEHICLE_TABLE v
                ON t.vehicle_id = v.vehicle_id
            WHERE v.vehicle_id IS NULL
        """)

        invalid_records = self.cursor.fetchall()

        self.assertEqual(
            len(invalid_records),
            0,
            "Invalid vehicle reference found"
        )

    # ======================================================
    # TEST CASE 13
    # ======================================================

    def test_13_customer_foreign_key_integrity(self):

        self.cursor.execute("""
            SELECT t.transaction_id
            FROM LEDGER_TRANSACTION_TABLE t
            LEFT JOIN CUSTOMER_TABLE c
                ON t.customer_id = c.customer_id
            WHERE t.customer_id IS NOT NULL
            AND c.customer_id IS NULL
        """)

        invalid_records = self.cursor.fetchall()

        self.assertEqual(
            len(invalid_records),
            0,
            "Invalid customer reference found"
        )

    # ======================================================
    # TEST CASE 14
    # ======================================================

    def test_14_vehicle_status(self):

        self.cursor.execute("""
            SELECT
                v.vehicle_id,
                CASE
                    WHEN EXISTS (
                        SELECT 1
                        FROM LEDGER_TRANSACTION_TABLE r
                        WHERE r.vehicle_id = v.vehicle_id
                        AND r.transaction_type = 'RENTAL'
                        AND NOT EXISTS (
                            SELECT 1
                            FROM LEDGER_TRANSACTION_TABLE ret
                            WHERE ret.related_transaction_id =
                                  r.transaction_id
                        )
                    )
                    THEN 'RENTED'
                    ELSE 'AVAILABLE'
                END AS vehicle_status
            FROM VEHICLE_TABLE v
        """)

        vehicles = self.cursor.fetchall()

        for vehicle in vehicles:

            self.assertIn(
                vehicle["vehicle_status"],
                ["RENTED", "AVAILABLE"],
                "Invalid vehicle status"
            )

    # ======================================================
    # TEST CASE 15
    # ======================================================

    def test_15_no_duplicate_returns(self):

        self.cursor.execute("""
            SELECT
                related_transaction_id,
                COUNT(*) AS return_count
            FROM LEDGER_TRANSACTION_TABLE
            WHERE transaction_type = 'RETURN'
            GROUP BY related_transaction_id
            HAVING COUNT(*) > 1
        """)

        duplicates = self.cursor.fetchall()

        self.assertEqual(
            len(duplicates),
            0,
            "Multiple returns found for the same rental"
        )


# ==========================================================
# CUSTOM TEST RESULT
# ==========================================================

class CustomTestResult(unittest.TextTestResult):

    def __init__(self, stream, descriptions, verbosity):

        super().__init__(stream, descriptions, verbosity)

        self.passed_count = 0

    def addSuccess(self, test):

        super().addSuccess(test)

        self.passed_count += 1


# ==========================================================
# CUSTOM TEST RUNNER
# ==========================================================

class CustomTestRunner(unittest.TextTestRunner):

    resultclass = CustomTestResult


# ==========================================================
# RUN TESTS
# ==========================================================

if __name__ == "__main__":

    suite = unittest.TestLoader().loadTestsFromTestCase(
        TestTransactionLedger
    )

    runner = CustomTestRunner(
        verbosity=2
    )

    result = runner.run(suite)

    total = result.testsRun
    passed = result.passed_count
    failed = len(result.failures)
    errors = len(result.errors)

    print("\n")
    print("==============================================")
    print("             FINAL TEST RESULT")
    print("==============================================")

    print(f"Total Test Cases : {total}")
    print(f"Passed           : {passed}")
    print(f"Failed           : {failed}")
    print(f"Errors           : {errors}")

    print("----------------------------------------------")

    if passed == total:
        print(f"SUCCESS: {passed} TEST CASES PASSED")
    else:
        print(f"RESULT: {passed} TEST CASES PASSED")

    print("==============================================")
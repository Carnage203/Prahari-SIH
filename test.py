import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from mongodb.mongo_client import detected

def test_connection():
    print("Attempting to connect to MongoDB and insert dummy data...")
    try:
        dummy_drone = {
            "drone_id": "test_user_123",
            "drone_type": "Test type",
            "drone_location": "Dummy location",
            "drone_timestamp": "2025-12-08T12:00:00Z"
        }

        print("Inserting document...")
        result = detected.insert_one(dummy_drone)
        print(f"Successfully inserted document with ID: {result.inserted_id}")

        print("Verifying insertion...")
        found = detected.find_one({"drone_id": "test_user_123"})
        print(f"Retrieved document: {found}")

    except Exception as e:
        with open("error.log", "w") as f:
            f.write(repr(e))
        print(f"Error connecting to MongoDB: {e}")
        print("Please ensure your MONGO_URL in .env is correct and your IP is whitelisted in MongoDB Atlas.")

if __name__ == "__main__":
    test_connection()
    
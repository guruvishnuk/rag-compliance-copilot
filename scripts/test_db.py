from app.database.connection import test_connection

result = test_connection()

print("Database connection successful!")
print("Connected database:", result[0])

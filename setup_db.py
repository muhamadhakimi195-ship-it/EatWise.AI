"""
Quick MongoDB setup for chat history system
Run this file once: python setup_collections.py
"""

from pymongo import MongoClient

# Connect to your existing MongoDB
mongo = MongoClient("mongodb://localhost:27017/gymbro")
db = mongo["gymbro_db"]

print("🔧 Setting up MongoDB collections for chat history...\n")

# 1. Sessions collection
print("Creating 'sessions' collection...")
sessions = db["sessions"]
sessions.create_index("token", unique=True)
sessions.create_index("expires_at")
print("   ✅ Sessions collection created")
print("   ✅ Index on 'token' (unique)")
print("   ✅ Index on 'expires_at'\n")

# 2. Conversations collection
print("Creating 'conversations' collection...")
conversations = db["conversations"]
conversations.create_index([("user_id", 1), ("created_at", -1)])
print("   ✅ Conversations collection created")
print("   ✅ Compound index on 'user_id' + 'created_at'\n")

# 3. Messages collection
print("Creating 'messages' collection...")
messages = db["messages"]
messages.create_index([("conversation_id", 1), ("created_at", 1)])
print("   ✅ Messages collection created")
print("   ✅ Compound index on 'conversation_id' + 'created_at'\n")

print("="*60)
print("✨ SETUP COMPLETE! ✨")
print("="*60)

# Display all collections
print("\n📊 Current collections in gymbro_db:")
for collection_name in db.list_collection_names():
    count = db[collection_name].count_documents({})
    print(f"   • {collection_name}: {count} documents")

print("\n" + "="*60)
print("🚀 Next steps:")
print("   1. Make sure you've updated main.py, chat.js, and chat.html")
print("   2. Run your FastAPI server: python main.py")
print("   3. Login at http://127.0.0.1:8000/login")
print("   4. Start chatting - everything will save automatically!")
print("="*60)

# Close connection
mongo.close()
print("\n✅ Done! MongoDB is ready for chat history.")
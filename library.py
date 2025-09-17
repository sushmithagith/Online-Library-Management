from supabase import create_client, Client
from dotenv import load_dotenv
import os
from datetime import datetime, timedelta

load_dotenv()
url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_KEY")

sb: Client = create_client(url, key)

# -------------------- MEMBER FUNCTIONS --------------------
def add_member(name, email):
    resp = sb.table("members").insert({"name": name, "email": email}).execute()
    return resp.data

def get_member(member_id):
    resp = sb.table("members").select("*").eq("member_id", member_id).execute()
    return resp.data

def update_member(member_id, name=None, email=None):
    update_data = {}
    if name: update_data["name"] = name
    if email: update_data["email"] = email
    resp = sb.table("members").update(update_data).eq("member_id", member_id).execute()
    return resp.data

def delete_member(member_id):
    # Check if member has borrowed books not returned
    resp = sb.table("borrow_records").select("*").eq("member_id", member_id).is_("return_date", None).execute()
    if resp.data:
        return None  # Cannot delete
    resp = sb.table("members").delete().eq("member_id", member_id).execute()
    return resp.data

# -------------------- BOOK FUNCTIONS --------------------
def add_book(title, author, category, stock):
    resp = sb.table("books").insert({"title": title, "author": author, "category": category, "stock": stock}).execute()
    return resp.data

def list_books():
    resp = sb.table("books").select("*").execute()
    return resp.data

def search_books(query):
    resp = sb.table("books").select("*").ilike("title", f"%{query}%").execute()
    return resp.data

def update_book_stock(book_id, stock):
    resp = sb.table("books").update({"stock": stock}).eq("book_id", book_id).execute()
    return resp.data

def delete_book(book_id):
    # Check if book is borrowed
    resp = sb.table("borrow_records").select("*").eq("book_id", book_id).is_("return_date", None).execute()
    if resp.data:
        return None  # Cannot delete
    resp = sb.table("books").delete().eq("book_id", book_id).execute()
    return resp.data

# -------------------- BORROW & RETURN --------------------
def borrow_book(member_id, book_id):
    try:
        # 1. Check stock
        book_resp = sb.table("books").select("*").eq("book_id", book_id).execute()
        if not book_resp.data:
            return "Book ID not found"
        book = book_resp.data[0]
        if book["stock"] <= 0:
            return "Book not available"

        # 2. Decrease stock & insert borrow record
        sb.table("books").update({"stock": book["stock"] - 1}).eq("book_id", book_id).execute()
        sb.table("borrow_records").insert({"member_id": member_id, "book_id": book_id}).execute()
        return "Book borrowed successfully"
    except Exception as e:
        return f"Transaction failed: {e}"

def return_book(record_id):
    try:
        record_resp = sb.table("borrow_records").select("*").eq("record_id", record_id).execute()
        if not record_resp.data:
            return "Borrow record not found"
        record = record_resp.data[0]
        if record["return_date"]:
            return "Book already returned"

        # Increase stock
        book_resp = sb.table("books").select("*").eq("book_id", record["book_id"]).execute()
        book = book_resp.data[0]
        sb.table("books").update({"stock": book["stock"] + 1}).eq("book_id", record["book_id"]).execute()
        sb.table("borrow_records").update({"return_date": datetime.utcnow().isoformat()}).eq("record_id", record_id).execute()
        return "Book returned successfully"
    except Exception as e:
        return f"Transaction failed: {e}"

# -------------------- REPORTS --------------------
def top_borrowed_books(limit=5):
    try:
        resp = sb.rpc("top_borrowed_books", {"limit_param": limit}).execute()
        return resp.data
    except Exception as e:
        return f"Report failed: {e}"

def overdue_members(days=14):
    cutoff = datetime.utcnow() - timedelta(days=days)
    resp = sb.table("borrow_records").select("member_id, book_id, borrow_date").is_("return_date", None).lt("borrow_date", cutoff.isoformat()).execute()
    return resp.data

def borrowed_count_per_member():
    try:
        resp = sb.rpc("borrow_count_per_member").execute()
        return resp.data
    except Exception as e:
        return f"Report failed: {e}"

# -------------------- COMMAND-LINE INTERFACE --------------------
def main_menu():
    while True:
        print("\n=== Online Library Management ===")
        print("1. Add Member")
        print("2. Add Book")
        print("3. List All Books")
        print("4. Search Books")
        print("5. Borrow Book")
        print("6. Return Book")
        print("7. Update Member Info")
        print("8. Update Book Stock")
        print("9. Delete Member")
        print("10. Delete Book")
        print("11. Top Borrowed Books")
        print("12. Overdue Members")
        print("13. Borrowed Count per Member")
        print("0. Exit")

        choice = input("Enter your choice: ").strip()

        if choice == "1":
            name = input("Member Name: ").strip()
            email = input("Member Email: ").strip()
            print(add_member(name, email))

        elif choice == "2":
            title = input("Book Title: ").strip()
            author = input("Author: ").strip()
            category = input("Category: ").strip()
            stock = int(input("Stock: ").strip())
            print(add_book(title, author, category, stock))

        elif choice == "3":
            books = list_books()
            for b in books:
                print(b)

        elif choice == "4":
            q = input("Search Query: ").strip()
            results = search_books(q)
            for b in results:
                print(b)

        elif choice == "5":
            member_id = int(input("Member ID: ").strip())
            book_id = int(input("Book ID: ").strip())
            print(borrow_book(member_id, book_id))

        elif choice == "6":
            record_id = int(input("Borrow Record ID: ").strip())
            print(return_book(record_id))

        elif choice == "7":
            member_id = int(input("Member ID: ").strip())
            name = input("New Name (press Enter to skip): ").strip() or None
            email = input("New Email (press Enter to skip): ").strip() or None
            print(update_member(member_id, name, email))

        elif choice == "8":
            book_id = int(input("Book ID: ").strip())
            stock = int(input("New Stock: ").strip())
            print(update_book_stock(book_id, stock))

        elif choice == "9":
            member_id = int(input("Member ID: ").strip())
            res = delete_member(member_id)
            if res:
                print("Member deleted:", res)
            else:
                print("Cannot delete member. They may have borrowed books.")

        elif choice == "10":
            book_id = int(input("Book ID: ").strip())
            res = delete_book(book_id)
            if res:
                print("Book deleted:", res)
            else:
                print("Cannot delete book. It may be borrowed.")

        elif choice == "11":
            print(top_borrowed_books())

        elif choice == "12":
            print(overdue_members())

        elif choice == "13":
            print(borrowed_count_per_member())

        elif choice == "0":
            print("Exiting...")
            break

        else:
            print("Invalid choice. Try again.")


if __name__ == "__main__":
    main_menu()

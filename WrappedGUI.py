import json
import tkinter as tk
import WrappedGuiFunctions as GUI
import random
import sqlite3
from DBFunctions import *

#Program to start the wrapped GUI

def display_wrapped(cursor, user_id, user_len):
    json_string = ""

    query = f"""
            SELECT json_wrap
            FROM user_wrap
            WHERE ID = {user_id}
            """
    json_strings = execute_query(cursor, query, print_query = False) #get the json string from the user_wrap table
    json_string = json_strings[0][0]
    
    query = f"""
            SELECT name
            FROM users
            WHERE ID = {user_id}
            """
    user_names = execute_query(cursor, query, print_query = False) #get the json string from the user_wrap table
    user_name = user_names[0][0]

    wrapped_attributes = json.loads(json_string) # Convert the JSON string into a Python list of dictionaries

    root = tk.Tk()

    # Configure the window settings
    root.title("Your Music Wrapped")
    root.geometry("1200x800")  # Width x Height in pixels
    
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)
    
    GUI.rainbow_bg(root, random.randint(1, 5000))
    GUI.final_summary(root, wrapped_attributes, user_name, user_len)

    root.mainloop()

if __name__ == "__main__":
    db = sqlite3.connect("music.db")
    cursor = db.cursor() #Create a cursor object to execute SQL commands
    
    query = """
            SELECT ID
            FROM user_wrap
            """
    
    users = execute_query(cursor, query, print_query = False)

    while(True):
        result = input("Press Enter for a random user, or type in a specific ID (press q to quit): ")
        if (result == "q"):
            break
        elif (result != ""):
            u_id = int(result)
        else:
            user_id = random.choice(users)
            u_id = user_id[0]
            
        display_wrapped(cursor, u_id, len(users))
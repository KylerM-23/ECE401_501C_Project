"""
Interact with the music database using functions from DBFunctions.py
"""

import sqlite3
import sys
from DBFunctions import *
from WrappedGUI import display_wrapped

def main():
    db = sqlite3.connect("music.db")
    cursor = db.cursor()
    
    while True:
        # Ask user for name and user_id
        user_name = input("Enter your username: ")
        user_id = input("Enter your user ID: ")

        # Check if their user name and user ID is found in the database
        cursor.execute(
            """
            SELECT *
            FROM users
            WHERE ID = ? AND name = ?""",
            (user_id, user_name)
        )

        user = cursor.fetchone()
        if not user:
            print("User not found\n")
            continue


        # If so, output their role name and give them options on what they'd like to do; else, print an error message
        cursor.execute(
            """
            SELECT name
            FROM user_roles JOIN roles ON user_roles.role_id = roles.ID
            WHERE user_id = ?""",
            (user_id,)
        )

        role = cursor.fetchall()
        
        print(f"Role for {user_name}: {role[0][0]}\n")

        # Inner loop for options menu (while user is logged in)
        while True:
            # Output their options/permissions based on their role(s)
            cursor.execute(
                """
                SELECT name
                FROM roles_permissions JOIN permissions ON roles_permissions.permission_id = permissions.ID
                WHERE role_id IN (
                    SELECT role_id
                    FROM user_roles
                    WHERE user_id = ?
                )
                """,
                (user_id,)
            )

            permissions = cursor.fetchall()
            print("Options:")
            option_number = 1
            for perm in permissions:
                print(f"{option_number}. {perm[0]}")
                option_number += 1
            print(f"{option_number}. View Wrapped")
            print(f"{option_number + 1}. Logout")
            print(f"{option_number + 2}. Exit")
            option = input("Select an option: ")

            if option == str(option_number):
                print("Viewing Wrapped\n")
                user_count = cursor.execute("SELECT COUNT(*) FROM user_wrap").fetchone()[0]
                display_wrapped(cursor, int(user_id), user_count)
            elif option == str(option_number + 1):
                print("Logging out\n")
                break
            elif option == str(option_number + 2):
                print("Exiting...\n")
                db.close()
                sys.exit(0)
            else:
                try:
                    selected_option = int(option)
                    if 1 <= selected_option < option_number:
                        print(f"Selected option: {permissions[selected_option - 1][0]}\n")
                        if permissions[selected_option - 1][0] == "Stream song":
                            track_name = input("Enter the track name to stream: ")
                            stream_song(cursor, track_name, user_id)
                            db.commit()
                        elif permissions[selected_option - 1][0] == "Upload song":
                            album_name = input("Enter the album name: ")
                            track_name = input("Enter the track name: ")
                            duration_ms = int(input("Enter the duration in milliseconds: "))
                            explicit = int(input("Enter 1 if explicit, 0 otherwise: "))
                            track_genre = input("Enter the track genre: ")
                            upload_song(cursor, user_id, user_name, album_name, track_name, duration_ms, explicit, track_genre)
                            db.commit()
                        elif permissions[selected_option - 1][0] == "Approve upload":
                            approve_upload(cursor)
                            db.commit()
                        elif permissions[selected_option - 1][0] == "Delete song":
                            delete_song(cursor)
                            db.commit()
                        print()
                    else:
                        print("Invalid option\n")
                except ValueError:
                    print("Invalid option\n")

if __name__ == "__main__":
    main()
import sqlite3, os

import CreateDataBase as CDB
import AddData as Data
import WrappedQueries as WQ

#Setup databases is a combination of CreateDataBase, AddData, and creating the wrapped queries.
#This is made as an all in one easy to call function

if __name__ == "__main__":
    delete = 0
    
    try:
        if os.path.isfile("music.db"):
            os.remove("music.db")
            
        print("Loading the Original Dataset")
        db = sqlite3.connect("music.db") #Open/create database file
        cursor = db.cursor()   #Create a cursor object to execute SQL commands

        CDB.load_data(db, "songs", "Data/songs.csv")        
        db.commit()	#save changes to DB
        
        #SQLITE does not allow for tables to add new constraints for primary keys
        #Need to recreate the tables and add constraints. :(
        
        print("Creating New Database")
        CDB.create_tables(cursor)
        CDB.separate_track_artists(cursor)
        CDB.fill_track_tables(cursor)
        CDB.create_index(cursor)
        
        cursor.execute("DROP TABLE songs;") #we are done using songs and can delete it
        db.commit()	#save changes to DB
        db.close()
        
        db = sqlite3.connect("music.db") #Open/create database file
        cursor = db.cursor()   #Create a cursor object to execute SQL commands

        print("Creating Roles & Permissions")
        Data.addRoles(cursor, "Listener", rID = 0)
        Data.addRoles(cursor, "Artist", rID = 1)
        Data.addRoles(cursor, "Admin", rID = 2)
    
        Data.addPermissions(cursor, "Stream song", pID = 0)
        Data.addPermissions(cursor, "Upload song", pID = 1)
        Data.addPermissions(cursor, "Approve upload", pID = 2)
        Data.addPermissions(cursor, "Delete song", pID = 3)
        
        Data.addPermissionsToRoles(cursor, rID = 0, pID = 0)
        Data.addPermissionsToRoles(cursor, rID = 1, pID = 0)
        Data.addPermissionsToRoles(cursor, rID = 1, pID = 1)
        Data.addPermissionsToRoles(cursor, rID = 2, pID = 0)
        Data.addPermissionsToRoles(cursor, rID = 2, pID = 1)
        Data.addPermissionsToRoles(cursor, rID = 2, pID = 2)
        Data.addPermissionsToRoles(cursor, rID = 2, pID = 3)
        
        print("Creating Artist & User Accounts and Assigning Roles")
        Data.create_artist_accounts(cursor)
        Data.add_random_users(cursor, 1000)

        Data.addUser(cursor, "KylerM23", uID = 23)
        Data.addUser(cursor, "Aiden", uID = 24)
        Data.addUser(cursor, "Levi", uID = 25)

        Data.addRolesToUsers(cursor, uID = 23, rID = 2)
        Data.addRolesToUsers(cursor, uID = 24, rID = 0)
        Data.addRolesToUsers(cursor, uID = 25, rID = 1)

        Data.load_team_data(cursor, "Data/User_Wrapped.csv")

        db.commit()
        db.close()
        
        print("Creating User Wraps")
        db = sqlite3.connect("music.db") #Open/create database file
        cursor = db.cursor()   #Create a cursor object to execute SQL commands
        
        WQ.create_wrapped_json_users(cursor)
        db.commit()
        
        db.close()
        
    except sqlite3.Error as e:
        db.close()
        print(f"An error occurred: {e}")
        delete = 1

    finally:

        if delete == 1:
            os.remove("music.db")

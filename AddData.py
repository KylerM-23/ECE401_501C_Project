import sqlite3
from DBFunctions import *
import random
import pandas as pd

#Functions to help add data to the database

def addUser(cursor, uName, uID = None, u_Start = 100000, u_End = 999999):
    #add user will add a user to the database and assign them an ID unless one is provided.
    
    if uID is None:
        while True:
            ID = random.randint(u_Start, u_End)
            cursor.execute("SELECT 1 FROM users WHERE ID = ?", (ID,))
            if cursor.fetchone() is None:
                break
    else:
        ID = uID

        cursor.execute("SELECT 1 FROM users WHERE ID = ?", (ID,))	#Check if the user already exists.
        if cursor.fetchone() is not None:
            return ID
        
    query = f"""
        INSERT INTO users (ID, name)
            VALUES 	(?, ?);
        """
    
    cursor.execute(query, (ID, uName))
    
    return ID

def addArtist(cursor, aName):
    return addUser(cursor, aName, u_Start = 10000, u_End = 99999) #Artists have a separate user ID range

def addListen(cursor, tID, uID, listensNum, fav):
    if tID is None:
        return
    
    query = f"""
            INSERT INTO listen (track_id, user_id, listen_count, favorite)
                VALUES 	('{tID}', {uID}, {listensNum}, {fav});
            """
    
    return execute_query(cursor, query)

def create_artist_accounts(cursor):
    all_artists = get_artists(cursor)
    
    for artist in all_artists:
        artist_id = addArtist(cursor, artist[0])
        addRolesToUsers(cursor, artist_id, 1)

def add_random_users(cursor, num_users, max_artist = 100, max_listen = 200):
    #add_random_users will create bot accounts that listen to a random number of artists and to a random amount of their songs.
    
    users = []
    
    all_artists = get_artists(cursor)
    
    for user in range(0, num_users):
        random_artist_num = random.randint(1, max_artist)		#covers people who listen to a few artists to the super fan
        
        uID = addUser(cursor, f"BOT{user}")	#add n number of users

        addRolesToUsers(cursor, uID, 0)
        
        ran_artists = random.sample(all_artists, random_artist_num)
        
        track_ids = set()
        
        for artist in ran_artists:
            
            query = """
                SELECT DISTINCT track_id
                FROM track_artist
                WHERE artist = ?;"""
        
            cursor.execute(query, (artist[0],))
            tracks = cursor.fetchall()
            
            for t_id in tracks:
                if t_id[0] in track_ids:
                    continue
                track_ids.add(t_id[0])

                if (int(random.uniform(0,1.99)) == 1):
                    fav = int(random.uniform(0,1.99))
                    addListen(cursor, t_id[0], uID, random.randint(1, max_listen), fav)

def addRoles(cursor, rName, rID):
    query = f"""
            INSERT INTO roles (ID, Name)
                VALUES 	(?, ?);
            """
    cursor.execute(query, (rID, rName))

    return

def addPermissions(cursor, pName, pID):
    query = f"""
            INSERT INTO permissions (ID, Name)
                VALUES 	(?, ?);
            """
    cursor.execute(query, (pID, pName))
    
    return

def addRolesToUsers(cursor, uID, rID):
    query = f"""
            INSERT INTO user_roles (user_id, role_id)
                VALUES 	(?, ?);
            """
    cursor.execute(query, (uID, rID))
    
    return

def addPermissionsToRoles(cursor, rID, pID):
    query = f"""
            INSERT INTO roles_permissions (role_id, permission_id)
                VALUES (?, ?);
            """

    cursor.execute(query, (rID, pID))

    return
        
def load_team_data(cursor, file):
    #special data addition for the team to make their own user and songs
    
    df = pd.read_csv(file)
    
    user_id = []
    user_name = []
    
    listens = []
    
    for row in df.itertuples():
        if int(row.User_ID) not in user_id:
            addUser(cursor, row.User_Name, uID = int(row.User_ID))
            user_id.append(int(row.User_ID))

        addListen(cursor, row.track_id, int(row.User_ID), int(row.Listens), int(row.Fav))
    
    return
    
if __name__ == "__main__":
    
    #demo code for adding data
    
    db = sqlite3.connect("music.db") #Open/create database file

    cursor = db.cursor()   #Create a cursor object to execute SQL commands

    create_artist_accounts(cursor)

    add_random_users(cursor, 200)
    
    load_team_data(cursor, "Data/User_Wrapped.csv")
        
    db.commit()
    db.close()

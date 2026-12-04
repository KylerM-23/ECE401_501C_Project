import sqlite3, os
import pandas as pd

delete = 0

# If the table exists, the program will fail and delete the one already found
# Just re-run. Will come up with a better solution later.

def load_data(db, table_name, file):
    df = pd.read_csv(file)
    df.to_sql(table_name, db, if_exists="replace", index=False)

def create_tables(cursor):
    cursor.execute(
        '''
        CREATE TABLE tracks (
            track_id         TEXT NOT NULL,
            album_name       TEXT NOT NULL,
            track_name       TEXT NOT NULL,
            popularity       INTEGER,
            duration_ms      INTEGER NOT NULL,
            explicit         TEXT NOT NULL,
            track_genre      TEXT NOT NULL,
            artist           TEXT NOT NULL,
            danceability     REAL,
            energy           REAL,
            key              INTEGER,
            loudness         REAL,
            mode             INTEGER,
            speechiness      REAL,
            acousticness     REAL,
            instrumentalness REAL,
            liveness         REAL,
            valence          REAL,
            tempo            REAL,
            time_signature   INTEGER,
            PRIMARY KEY (track_id, artist, track_genre)
        );
        ''')

def separate_track_artists(cursor):
    cursor.execute('''
        SELECT DISTINCT track_id, album_name, track_name, popularity, duration_ms, explicit, track_genre, artists, danceability, energy, key,
                        loudness, mode, speechiness, acousticness, instrumentalness, liveness, valence, tempo, time_signature
        FROM songs
        WHERE track_id IS NOT NULL AND artists IS NOT NULL AND album_name IS NOT NULL
    ''')
    
    songs = cursor.fetchall()
    normalized_data = []
    
    for song in songs:
        artists = song[7].split(';') if ';' in song[7] else [song[7]]
        for artist in artists:
            normalized_data.append((*song[:7], artist.strip(), *song[8:]))
            
    query = '''
        INSERT OR IGNORE INTO tracks (
            track_id, album_name, track_name, popularity, duration_ms, explicit, track_genre, artist, danceability, energy, key,
            loudness, mode, speechiness, acousticness, instrumentalness, liveness, valence, tempo, time_signature
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
    '''
    
    cursor.executemany(query, normalized_data)
        

if __name__ == "__main__":
    try:
        if os.path.isfile("music.db"):
            os.remove("music.db")
            
        db = sqlite3.connect("music.db") #Open/create database file

        cursor = db.cursor()   #Create a cursor object to execute SQL commands

        load_data(db, "songs", "Data/songs.csv")
        
        db.commit()	#save changes to DB
        
        #SQLITE does not allow for tables to add new constraints for primary keys
        #Need to recreate the tables and add constraints. :(
        
        create_tables(cursor)
        
        separate_track_artists(cursor)
        
        cursor.execute("DROP TABLE songs;") #we are done using songs and can delete it
        
        db.commit()	#save changes to DB

    except sqlite3.Error as e:
        print(f"An error occurred: {e}")
        delete = 1

    finally:
        db.close()

        if delete == 1:
            os.remove("music.db")

import sqlite3
import random
import string
from WrappedQueries import build_wrapped_json

#DBFunctions contains commonly used functions to help interacting with the database

def execute_query(cursor, query, print_query = False):
    #Execute + print query for debug
    
    if print_query:
        print(query)
    
    try:
        cursor.execute(query)
    
    except sqlite3.Error as e:
        print(f"An error occurred: {e}")
        
    return cursor.fetchall()

def get_artists(cursor):
    query = f"""
            SELECT DISTINCT artist
            FROM track_artist"""
    
    return execute_query(cursor, query)

def find_track_ID(cursor, track_name, album_name = None, artist_name = None):
    #This function will find the track_ID based on if you provide the track name along with the album and artist
    
    predicate = f" WHERE track_name = '{track_name}'"
    
    if album_name is not None:
        predicate = predicate + f" AND album_name = '{album_name}'"
        
    if artist_name is not None:
        query = f"""
            WITH artist_temp(track_id) AS (
                SELECT DISTINCT track_id
                FROM track_artist
                WHERE artist = """ + "'" + artist_name + "')" + f"""
            
            SELECT DISTINCT track_id
            FROM tracks JOIN artist_temp USING (track_id)""" + predicate + ";"

    else:
        query = f"""
            SELECT DISTINCT track_id
            FROM tracks """ + predicate + ";"
        
    tracks = execute_query(cursor, query)
    
    if (len(tracks) > 0):
        if (len(tracks) > 1):
            print("Multiple Tracks returned. Returning the first result.")
            print(query)
            
        return tracks[0][0]
    else:
        print("No tracks found")
        return None

def stream_song(cursor, track_name, user_id):
    # Check by track_name if track exists in tracks table; if so, find the track_id, and add it to user's listen table
    track_id = find_track_ID(cursor, track_name)
    if track_id is None:
        return

    print(f"Streaming track: {track_name}")

    # Check if user has already listened to this track; if so, update listen_count by 1
    cursor.execute(
        """
        SELECT listen_count
        FROM listen
        WHERE user_id = ? AND track_id = ?;
        """,
        (user_id, track_id),
    )

    listen = cursor.fetchone()

    if listen is not None:
        cursor.execute(
            """
            UPDATE listen
            SET listen_count = listen_count + 1
            WHERE user_id = ? AND track_id = ?;
            """,
            (user_id, track_id),
        )
    else:
        # Insert a new listen record with listen_count set to 1
        cursor.execute(
            """
            INSERT INTO listen (user_id, track_id, listen_count)
            VALUES (?, ?, 1);
            """,
            (user_id, track_id),
        )
    
    # Regenerate wrapped data for the user
    json_str = build_wrapped_json(cursor, int(user_id))
    cursor.execute(
        """
        INSERT OR REPLACE INTO user_wrap (ID, json_wrap)
        VALUES (?, ?)
        """,
        (int(user_id), json_str)
    )
        
def upload_song(cursor, artist_id, artist_name, album_name, track_name, duration_ms, explicit, track_genre):
    # Check if user's role is 1 (artist) or 2 (admin); if 0 (listener), access denied
    cursor.execute(
        """
        SELECT 1
        FROM user_roles
        WHERE user_id = ? AND role_id IN (1, 2)
        LIMIT 1;
        """,
        (artist_id,),
    )

    if cursor.fetchone() is None:
        print("ACCESS DENIED; user does not have permission to perform task")
        return

    submission_id = random.randint(100000, 999999)
    cursor.execute(
        """
        INSERT INTO artist_submission (submission_id, artist_id, artist_name, album_name, track_name, duration_ms, explicit, track_genre)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            submission_id,
            artist_id,
            artist_name,
            album_name,
            track_name,
            duration_ms,
            explicit,
            track_genre,
        ),
    )

    print(f"Song submitted with submission ID: {submission_id}")
    print("Waiting to be approved by admin")

def generate_unique_track_id(cursor, length=22):
    """
    Generate a unique random track_id with mix of uppercase, lowercase, and digits.
    Ensures the generated ID is not already present in the tracks table.
    
    Args:
        cursor: Database cursor
        length: Length of track_id (default: 22)
    
    Returns:
        str: A unique track_id
    """
    characters = string.ascii_letters + string.digits
    
    while True:
        # Generate random ID with specified length
        track_id = ''.join(random.choice(characters) for _ in range(length))
        
        # Check if ID already exists in tracks table
        cursor.execute(
            """
            SELECT 1
            FROM tracks
            WHERE track_id = ?
            LIMIT 1;
            """,
            (track_id,)
        )
        
        # If ID doesn't exist, return it
        if cursor.fetchone() is None:
            return track_id

def approve_upload(cursor):
    # Check if artist_submission table has an entry; if so, create a track_id and approve the submission by updating the tracks, track_genre, and track_artist tables
    cursor.execute(
        """
        SELECT submission_id, artist_id, artist_name, album_name, track_name, duration_ms, explicit, track_genre
        FROM artist_submission
        LIMIT 1;
        """
    )

    submission = cursor.fetchone()
    if submission is None:
        print("No submissions to approve")
        return

    # Create a new unique track_id for the approved submission
    track_id = generate_unique_track_id(cursor)

    submission_id, artist_id, artist_name, album_name, track_name, duration_ms, explicit, track_genre = submission

    # Insert into tracks table with the generated track_id
    cursor.execute(
        """
        INSERT INTO tracks (track_id, track_name, album_name, duration_ms, explicit)
        VALUES (?, ?, ?, ?, ?);
        """,
        (track_id, track_name, album_name, duration_ms, explicit)
    )

    # Insert into track_genre table
    cursor.execute(
        """
        INSERT INTO track_genre (track_id, track_genre)
        VALUES (?, ?);
        """,
        (track_id, track_genre)
    )

    # Insert into track_artist table
    cursor.execute(
        """
        INSERT INTO track_artist (track_id, artist)
        VALUES (?, ?);
        """,
        (track_id, artist_name)
    )

    # Delete the approved submission from artist_submission table
    cursor.execute(
        """
        DELETE FROM artist_submission
        WHERE submission_id = ?;
        """,
        (submission_id,)
    )

    print(f"Approved submission ID: {submission_id}")

def delete_song(cursor):
    track_name = input("Enter the track name to delete: ")
    track_id = find_track_ID(cursor, track_name)
    if track_id is None:
        return

    # Delete from track_artist table
    cursor.execute(
        """
        DELETE FROM track_artist
        WHERE track_id = ?;
        """,
        (track_id,)
    )

    # Delete from track_genre table
    cursor.execute(
        """
        DELETE FROM track_genre
        WHERE track_id = ?;
        """,
        (track_id,)
    )

    # Delete from track_attributes table
    cursor.execute(
        """
        DELETE FROM track_attributes
        WHERE track_id = ?;
        """,
        (track_id,)
    )

    # Delete from tracks table
    cursor.execute(
        """
        DELETE FROM tracks
        WHERE track_id = ?;
        """,
        (track_id,)
    )

    print(f"Deleted track: {track_name}")
    
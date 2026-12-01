import sqlite3
import random
from WrappedQueries import build_wrapped_json

def execute_query(cursor, query, print_query = False):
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
        print(query)
        return None

def stream_song(cursor, track_name, user_id):
    # Check by track_name if track exists in tracks table; if so, find the track_id, and add it to user's listen table
    cursor.execute(
        """
        SELECT track_id
        FROM tracks
        WHERE track_name = ?;
        """,
        (track_name,),
    )

    track = cursor.fetchone()

    if track is None:
        print("Track not found")
        return
    
    track_id = track[0]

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
        
def upload_song(cursor, artist_id, album_name, track_name, duration_ms, explicit, track_genre):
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
        INSERT INTO artist_submission (submission_id, artist_id, album_name, track_name, duration_ms, explicit, track_genre)
        VALUES (?, ?, ?, ?, ?, ?, ?);
        """,
        (
            submission_id,
            artist_id,
            album_name,
            track_name,
            duration_ms,
            explicit,
            track_genre,
        ),
    )
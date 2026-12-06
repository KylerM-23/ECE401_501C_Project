"""
Quick test script to measure RBAC permission query performance
Tests query speed with and without indexes on user_roles and roles_permissions tables
Reduced iterations for faster results
"""

import sqlite3
import time
import statistics
from typing import List, Tuple

def get_user_ids(cursor) -> List[int]:
    """Retrieve all user IDs from the database"""
    cursor.execute("SELECT ID FROM users")
    return [row[0] for row in cursor.fetchall()]

def permission_query(cursor, user_id: int) -> List[str]:
    """Execute the RBAC permission query"""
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
    return [row[0] for row in cursor.fetchall()]

def test_query_performance(db_path: str, num_iterations: int = 20, test_name: str = "RBAC Query Performance") -> dict:
    """
    Test the RBAC permission query performance
    
    Args:
        db_path: Path to the database
        num_iterations: Number of times to run the query per user
        test_name: Name of the test
        
    Returns:
        Dictionary containing performance statistics
    """
    print(f"\n{test_name}")
    print("-" * 60)
    
    db = sqlite3.connect(db_path)
    cursor = db.cursor()
    
    # Get all user IDs
    user_ids = get_user_ids(cursor)
    print(f"Users in database: {len(user_ids)}")
    
    # Warm up - run a few queries to avoid cold start effects
    print("Warming up...")
    for user_id in user_ids[:5]:
        permission_query(cursor, user_id)
    
    # Test queries
    print(f"Running {num_iterations} iterations × {len(user_ids)} users = {num_iterations * len(user_ids)} total queries...")
    execution_times = []
    
    for iteration in range(num_iterations):
        for user_id in user_ids:
            start_time = time.perf_counter()
            permissions = permission_query(cursor, user_id)
            end_time = time.perf_counter()
            
            execution_time = (end_time - start_time) * 1000  # Convert to milliseconds
            execution_times.append(execution_time)
        
        if (iteration + 1) % 5 == 0:
            print(f"  Progress: {iteration + 1}/{num_iterations}")
    
    db.close()
    
    # Calculate statistics
    results = {
        'total_queries': len(execution_times),
        'min_time_ms': min(execution_times),
        'max_time_ms': max(execution_times),
        'avg_time_ms': statistics.mean(execution_times),
        'median_time_ms': statistics.median(execution_times),
        'stdev_time_ms': statistics.stdev(execution_times) if len(execution_times) > 1 else 0,
        'total_time_ms': sum(execution_times),
    }
    
    return results

def create_rbac_indexes(db_path: str):
    """Create indexes on user_roles and roles_permissions for optimization"""
    db = sqlite3.connect(db_path)
    cursor = db.cursor()
    
    print("\nCreating RBAC indexes...")
    try:
        cursor.execute("CREATE INDEX idx_user_roles_user_id ON user_roles(user_id);")
        print("  [+] Created index on user_roles(user_id)")
    except sqlite3.OperationalError:
        print("  [+] Index on user_roles(user_id) already exists")
    
    try:
        cursor.execute("CREATE INDEX idx_roles_permissions_role_id ON roles_permissions(role_id);")
        print("  [+] Created index on roles_permissions(role_id)")
    except sqlite3.OperationalError:
        print("  [+] Index on roles_permissions(role_id) already exists")
    
    db.commit()
    db.close()

def drop_rbac_indexes(db_path: str):
    """Drop the RBAC indexes to test performance without them"""
    db = sqlite3.connect(db_path)
    cursor = db.cursor()
    
    print("\nRemoving RBAC indexes...")
    try:
        cursor.execute("DROP INDEX idx_user_roles_user_id;")
        print("  [+] Dropped index on user_roles(user_id)")
    except sqlite3.OperationalError:
        print("  [+] Index on user_roles(user_id) does not exist")
    
    try:
        cursor.execute("DROP INDEX idx_roles_permissions_role_id;")
        print("  [+] Dropped index on roles_permissions(role_id)")
    except sqlite3.OperationalError:
        print("  [+] Index on roles_permissions(role_id) does not exist")
    
    db.commit()
    db.close()

def print_results(results: dict):
    """Pretty print the results"""
    print(f"\nResults:")
    print(f"  Total queries:          {results['total_queries']}")
    print(f"  Min time:               {results['min_time_ms']:.4f} ms")
    print(f"  Max time:               {results['max_time_ms']:.4f} ms")
    print(f"  Average time:           {results['avg_time_ms']:.4f} ms")
    print(f"  Median time:            {results['median_time_ms']:.4f} ms")
    print(f"  Standard deviation:     {results['stdev_time_ms']:.4f} ms")
    print(f"  Total execution time:   {results['total_time_ms']:.2f} ms ({results['total_time_ms']/1000:.2f} sec)")

def main():
    db_path = "music.db"
    num_iterations = 20
    
    print("=" * 60)
    print("RBAC Permission Query Performance Test")
    print("=" * 60)
    
    # Test without indexes (original state)
    print("\nPhase 1: Testing WITHOUT RBAC Indexes")
    drop_rbac_indexes(db_path)
    results_without_indexes = test_query_performance(db_path, num_iterations, "RBAC Query Performance - WITHOUT Indexes")
    print_results(results_without_indexes)
    
    # Test with indexes (optimized state)
    print("\n" + "=" * 60)
    print("\nPhase 2: Testing WITH RBAC Indexes")
    create_rbac_indexes(db_path)
    results_with_indexes = test_query_performance(db_path, num_iterations, "RBAC Query Performance - WITH Indexes")
    print_results(results_with_indexes)
    
    # Calculate improvement
    print("\n" + "=" * 60)
    print("Performance Improvement Analysis")
    print("=" * 60)
    avg_improvement = results_without_indexes['avg_time_ms'] - results_with_indexes['avg_time_ms']
    pct_improvement = (avg_improvement / results_without_indexes['avg_time_ms']) * 100
    
    print(f"\nAverage Query Time:")
    print(f"  Without indexes:        {results_without_indexes['avg_time_ms']:.4f} ms")
    print(f"  With indexes:           {results_with_indexes['avg_time_ms']:.4f} ms")
    print(f"  Improvement:            {avg_improvement:.4f} ms ({pct_improvement:.1f}% faster)")
    
    if results_with_indexes['avg_time_ms'] > 0:
        speedup = results_without_indexes['avg_time_ms'] / results_with_indexes['avg_time_ms']
        print(f"  Speedup factor:         {speedup:.2f}x")
    
    # Export results to file
    export_results(results_without_indexes, results_with_indexes)
    print("\n[+] Performance test complete!")

def export_results(results_without: dict, results_with: dict):
    """Export results to a text file for reference"""
    with open('rbac_performance_results.txt', 'w') as f:
        f.write("RBAC Permission Query Performance Test Results\n")
        f.write("=" * 60 + "\n\n")
        
        f.write("WITHOUT RBAC INDEXES:\n")
        f.write(f"  Total queries:    {results_without['total_queries']}\n")
        f.write(f"  Min time:         {results_without['min_time_ms']:.4f} ms\n")
        f.write(f"  Max time:         {results_without['max_time_ms']:.4f} ms\n")
        f.write(f"  Average time:     {results_without['avg_time_ms']:.4f} ms\n")
        f.write(f"  Median time:      {results_without['median_time_ms']:.4f} ms\n")
        f.write(f"  Std deviation:    {results_without['stdev_time_ms']:.4f} ms\n\n")
        
        f.write("WITH RBAC INDEXES:\n")
        f.write(f"  Total queries:    {results_with['total_queries']}\n")
        f.write(f"  Min time:         {results_with['min_time_ms']:.4f} ms\n")
        f.write(f"  Max time:         {results_with['max_time_ms']:.4f} ms\n")
        f.write(f"  Average time:     {results_with['avg_time_ms']:.4f} ms\n")
        f.write(f"  Median time:      {results_with['median_time_ms']:.4f} ms\n")
        f.write(f"  Std deviation:    {results_with['stdev_time_ms']:.4f} ms\n\n")
        
        avg_improvement = results_without['avg_time_ms'] - results_with['avg_time_ms']
        pct_improvement = (avg_improvement / results_without['avg_time_ms']) * 100
        speedup = results_without['avg_time_ms'] / results_with['avg_time_ms'] if results_with['avg_time_ms'] > 0 else 0
        
        f.write("PERFORMANCE IMPROVEMENT:\n")
        f.write(f"  Average improvement: {avg_improvement:.4f} ms ({pct_improvement:.1f}% faster)\n")
        f.write(f"  Speedup factor:      {speedup:.2f}x\n")
    
    print(f"Results exported to: rbac_performance_results.txt")

if __name__ == "__main__":
    main()

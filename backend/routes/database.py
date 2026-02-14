"""
Database routes for CRUD operations and schema management.
Handles all database-related API endpoints.
"""

from flask import Blueprint, jsonify, request
from datetime import datetime
import os
import sys

# Add the backend directory to Python path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

database_bp = Blueprint('database', __name__)

@database_bp.route('/schema', methods=['GET'])
def get_schema():
    """Get database schema information."""
    try:
        from ..services.database_service import DatabaseService
        db_service = DatabaseService()
        schema = db_service.get_schema()
        
        return jsonify({
            'success': True,
            'schema': schema,
            'timestamp': datetime.utcnow().isoformat()
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 500

@database_bp.route('/tables', methods=['GET'])
def get_tables():
    """Get list of all tables in the database."""
    try:
        from ..services.database_service import DatabaseService
        db_service = DatabaseService()
        tables = db_service.get_tables()
        
        return jsonify({
            'success': True,
            'tables': tables,
            'count': len(tables),
            'timestamp': datetime.utcnow().isoformat()
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 500

@database_bp.route('/tables/<table_name>', methods=['GET'])
def get_table_info(table_name):
    """Get detailed information about a specific table."""
    try:
        from ..services.database_service import DatabaseService
        db_service = DatabaseService()
        table_info = db_service.get_table_info(table_name)
        
        return jsonify({
            'success': True,
            'table': table_name,
            'info': table_info,
            'timestamp': datetime.utcnow().isoformat()
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'table': table_name,
            'timestamp': datetime.utcnow().isoformat()
        }), 500

@database_bp.route('/query', methods=['POST'])
def execute_query():
    """Execute a SQL query and return results."""
    try:
        data = request.get_json()
        if not data or 'query' not in data:
            return jsonify({
                'success': False,
                'error': 'Query is required in request body',
                'timestamp': datetime.utcnow().isoformat()
            }), 400
        
        query = data['query']
        limit = data.get('limit', 1000)  # Default limit to prevent large result sets
        
        from ..services.database_service import DatabaseService
        from ..utils.validators import validate_sql_query
        
        # Validate the query for safety
        is_valid, error_message = validate_sql_query(query)
        if not is_valid:
            return jsonify({
                'success': False,
                'error': f'Invalid query: {error_message}',
                'timestamp': datetime.utcnow().isoformat()
            }), 400
        
        db_service = DatabaseService()
        results = db_service.execute_query(query, limit=limit)
        
        return jsonify({
            'success': True,
            'query': query,
            'results': results['data'],
            'columns': results['columns'],
            'row_count': results['row_count'],
            'execution_time': results['execution_time'],
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 500

@database_bp.route('/data/<table_name>', methods=['GET'])
def get_table_data(table_name):
    """Get data from a specific table with optional pagination."""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 100, type=int)
        
        # Limit per_page to prevent excessive data transfer
        per_page = min(per_page, 1000)
        
        from ..services.database_service import DatabaseService
        db_service = DatabaseService()
        data = db_service.get_table_data(table_name, page=page, per_page=per_page)
        
        return jsonify({
            'success': True,
            'table': table_name,
            'data': data['data'],
            'columns': data['columns'],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total_rows': data['total_rows'],
                'total_pages': data['total_pages']
            },
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'table': table_name,
            'timestamp': datetime.utcnow().isoformat()
        }), 500

@database_bp.route('/insert/<table_name>', methods=['POST'])
def insert_data(table_name):
    """Insert new data into a table."""
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'error': 'Data is required in request body',
                'timestamp': datetime.utcnow().isoformat()
            }), 400
        
        from ..services.database_service import DatabaseService
        db_service = DatabaseService()
        result = db_service.insert_data(table_name, data)
        
        return jsonify({
            'success': True,
            'table': table_name,
            'inserted_id': result.get('inserted_id'),
            'affected_rows': result.get('affected_rows'),
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'table': table_name,
            'timestamp': datetime.utcnow().isoformat()
        }), 500

@database_bp.route('/update/<table_name>/<int:record_id>', methods=['PUT'])
def update_data(table_name, record_id):
    """Update data in a table."""
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'error': 'Data is required in request body',
                'timestamp': datetime.utcnow().isoformat()
            }), 400
        
        from ..services.database_service import DatabaseService
        db_service = DatabaseService()
        result = db_service.update_data(table_name, record_id, data)
        
        return jsonify({
            'success': True,
            'table': table_name,
            'record_id': record_id,
            'affected_rows': result.get('affected_rows'),
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'table': table_name,
            'record_id': record_id,
            'timestamp': datetime.utcnow().isoformat()
        }), 500

@database_bp.route('/delete/<table_name>/<int:record_id>', methods=['DELETE'])
def delete_data(table_name, record_id):
    """Delete data from a table."""
    try:
        from ..services.database_service import DatabaseService
        db_service = DatabaseService()
        result = db_service.delete_data(table_name, record_id)
        
        return jsonify({
            'success': True,
            'table': table_name,
            'record_id': record_id,
            'affected_rows': result.get('affected_rows'),
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'table': table_name,
            'record_id': record_id,
            'timestamp': datetime.utcnow().isoformat()
        }), 500

@database_bp.route('/backup', methods=['POST'])
def create_backup():
    """Create a database backup."""
    try:
        from ..services.database_service import DatabaseService
        db_service = DatabaseService()
        backup_file = db_service.create_backup()
        
        return jsonify({
            'success': True,
            'backup_file': backup_file,
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 500

import os
from flask_sqlalchemy import SQLAlchemy
from flask import current_app, g
import click

# Initialize SQLAlchemy 
db = SQLAlchemy()

def init_db(app):
    # MySQL connection configuration
    username = os.getenv('MYSQL_USERNAME', 'your_username')
    password = os.getenv('MYSQL_PASSWORD', 'your_password')
    hostname = os.getenv('MYSQL_HOSTNAME', 'localhost')
    database = os.getenv('MYSQL_DATABASE', 'your_database_name')

    # Configure the database URI
    app.config['SQLALCHEMY_DATABASE_URI'] = f'mysql+pymysql://{username}:{password}@{hostname}/{database}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    # Initialize SQLAlchemy with the app
    db.init_app(app)

def create_tables():
    """Create all database tables"""
    with current_app.app_context():
        db.create_all()

@click.command('init-db')
def init_db_command():
    """Clear the existing data and create new tables."""
    create_tables()
    click.echo('Initialized the MySQL database.')

def init_app(app):
    # Initialize database
    init_db(app)
    # Add the init-db command to Flask CLI
    app.cli.add_command(init_db_command)
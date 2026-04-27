from sqlalchemy import MetaData, Table, Column, Integer, String, Text, DateTime, ForeignKey, PickleType
from db import engine

metadata = MetaData()

users_table = Table('users', metadata,
    Column('id', Integer, primary_key=True),
    Column('username', String(80), unique=True, nullable=False),
    Column('email', String(120), unique=True, nullable=False),
    Column('password', String(256), nullable=False),
    Column('phone', String(20)),
    Column('age', Integer),
    Column('major', String(120)),
    Column('created_at', DateTime),
    Column('updated_at', DateTime)
)

skills_table = Table('skills', metadata,
    Column('id', Integer, primary_key=True),
    Column('name', String(100), unique=True, nullable=False),
    Column('description', Text),
    Column('created_at', DateTime),
    Column('updated_at', DateTime)
)

user_skills_table = Table('user_skills', metadata,
    Column('id', Integer, primary_key=True),
    Column('user_id', Integer, ForeignKey('users.id'), nullable=False),
    Column('skill_id', Integer, ForeignKey('skills.id'), nullable=False),
    Column('proficiency_level', String(20), default='beginner'),
    Column('created_at', DateTime),
    Column('updated_at', DateTime)
)

courses_table = Table('courses', metadata,
    Column('id', Integer, primary_key=True),
    Column('title', String(200), nullable=False),
    Column('description', Text),
    Column('instructor', String(150)),
    Column('skill_requirements', Text),
    Column('created_at', DateTime),
    Column('updated_at', DateTime)
)

course_vectors_table = Table('course_vectors', metadata,
    Column('id', Integer, primary_key=True),
    Column('course_id', Integer, ForeignKey('courses.id'), unique=True, nullable=False),
    Column('embedding_vector', PickleType, nullable=False),
    Column('created_at', DateTime),
    Column('updated_at', DateTime)
)
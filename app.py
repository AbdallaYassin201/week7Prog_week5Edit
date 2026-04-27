import os
from datetime import datetime, timedelta, timezone
from functools import wraps

from flask import Flask, request, jsonify, render_template, redirect, url_for
import jwt                     # PyJWT (not the JWT class)
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import select, insert, update, func, or_
from config import Config
from db import engine
from models import (
    users_table, skills_table, user_skills_table,
    courses_table, course_vectors_table
)
from ai_service import (
    generate_course_embedding,
    generate_user_profile_embedding,
    cosine_sim
)
import numpy as np

app = Flask(__name__)
app.config.from_object(Config)

JWT_SECRET = app.config['JWT_SECRET_KEY']
JWT_ALG = 'HS256'
JWT_EXP = timedelta(hours=24)

def create_access_token(identity: str):
    """Create a signed JWT token that expires in 24 hours."""
    payload = {
        'sub': identity,
        'iat': datetime.now(timezone.utc),
        'exp': datetime.now(timezone.utc) + JWT_EXP
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALG)

def decode_token(token: str):
    """Decode and verify a JWT token; raises on invalid/expired."""
    return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALG])

def jwt_required(f):
    """Decorator – requires valid Bearer token in Authorization header."""
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.headers.get('Authorization', '')
        if not auth.startswith('Bearer '):
            return jsonify({'error': 'Missing or invalid token'}), 401
        token = auth.split(' ')[1]
        try:
            payload = decode_token(token)
            request.user_id = int(payload['sub'])
        except Exception:
            return jsonify({'error': 'Invalid or expired token'}), 401
        return f(*args, **kwargs)
    return decorated

def jwt_optional(f):
    """Decorator – if token is provided, store user_id in request; never fails."""
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.headers.get('Authorization', '')
        if auth.startswith('Bearer '):
            try:
                payload = decode_token(auth.split(' ')[1])
                request.user_id = int(payload['sub'])
            except Exception:
                pass   # ignore invalid optional token
        return f(*args, **kwargs)
    return decorated

# ---------- Template Routes ----------
@app.route('/')
def index():
    return redirect(url_for('login_page'))

@app.route('/login')
def login_page():
    return render_template('login.html')

@app.route('/register')
def register_page():
    return render_template('register.html')

@app.route('/courses')
def courses_page():
    return render_template('courses.html')

@app.route('/courses/<int:course_id>')
def course_details_page(course_id):
    return render_template('course_details.html', course_id=course_id)

@app.route('/recommendations')
def recommendations_page():
    return render_template('recommendations.html')

@app.route('/profile')
def profile_page():
    return render_template('profile.html')

# ---------- Auth API ----------
@app.route('/api/auth/register', methods=['POST'])
def register():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid JSON'}), 400

    username = data.get('username')
    email = data.get('email')
    password = data.get('password')
    phone = data.get('phone')
    age = data.get('age')
    major = data.get('major')
    skills = data.get('skills', [])

    if not username or not email or not password:
        return jsonify({'error': 'Missing required fields'}), 400

    hashed_pw = generate_password_hash(password)

    with engine.connect() as conn:
        # Check existing email
        if conn.execute(select(users_table.c.id).where(users_table.c.email == email)).first():
            return jsonify({'error': 'Email already registered'}), 400

        trans = conn.begin()
        try:
            ins = insert(users_table).values(
                username=username, email=email, password=hashed_pw,
                phone=phone, age=age, major=major,
                created_at=datetime.utcnow(), updated_at=datetime.utcnow()
            )
            result = conn.execute(ins)
            user_id = result.inserted_primary_key[0]

            for sk in skills:
                skill_name = sk.get('name')
                proficiency = sk.get('proficiency', 'beginner')
                if not skill_name:
                    continue
                # get or create skill
                skill_row = conn.execute(
                    select(skills_table.c.id).where(skills_table.c.name == skill_name)
                ).first()
                if skill_row:
                    skill_id = skill_row[0]
                else:
                    ins_skill = insert(skills_table).values(
                        name=skill_name,
                        created_at=datetime.utcnow(),
                        updated_at=datetime.utcnow()
                    )
                    skill_result = conn.execute(ins_skill)
                    skill_id = skill_result.inserted_primary_key[0]

                conn.execute(
                    insert(user_skills_table).values(
                        user_id=user_id,
                        skill_id=skill_id,
                        proficiency_level=proficiency,
                        created_at=datetime.utcnow(),
                        updated_at=datetime.utcnow()
                    )
                )
            trans.commit()
        except Exception:
            trans.rollback()
            raise

    token = create_access_token(identity=str(user_id))
    return jsonify({
        'user': {'id': user_id, 'username': username, 'email': email},
        'token': token
    }), 201

@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')

    with engine.connect() as conn:
        row = conn.execute(select(users_table).where(users_table.c.email == email)).first()
        if not row or not check_password_hash(row.password, password):
            return jsonify({'error': 'Invalid credentials'}), 401

        token = create_access_token(identity=str(row.id))
        return jsonify({
            'user': {'id': row.id, 'username': row.username, 'email': row.email},
            'token': token
        })

@app.route('/api/users/me', methods=['GET'])
@jwt_required
def get_me():
    user_id = request.user_id
    with engine.connect() as conn:
        user_row = conn.execute(select(users_table).where(users_table.c.id == user_id)).first()
        if not user_row:
            return jsonify({'error': 'User not found'}), 404

        skill_rows = conn.execute(
            select(
                user_skills_table.c.skill_id,
                user_skills_table.c.proficiency_level,
                skills_table.c.name,
                skills_table.c.id.label('skill_id')
            ).select_from(
                user_skills_table.join(skills_table,
                    user_skills_table.c.skill_id == skills_table.c.id)
            ).where(user_skills_table.c.user_id == user_id)
        ).fetchall()

        skills_list = [{
            'id': sk.skill_id,
            'name': sk.name,
            'proficiency': sk.proficiency_level
        } for sk in skill_rows]

        return jsonify({
            'id': user_row.id,
            'username': user_row.username,
            'email': user_row.email,
            'phone': user_row.phone,
            'age': user_row.age,
            'major': user_row.major,
            'skills': skills_list,
            'created_at': user_row.created_at.isoformat() if user_row.created_at else None
        })

# ---------- Course API ----------
@app.route('/api/courses', methods=['GET'])
@jwt_optional
def get_courses():
    q = request.args.get('q', '')
    skill_filter = request.args.get('skill')
    instructor = request.args.get('instructor')
    page = request.args.get('page', 1, type=int)
    limit = request.args.get('limit', 12, type=int)
    sort = request.args.get('sort', 'relevance')

    query = select(courses_table)

    if q:
        query = query.where(
            or_(
                courses_table.c.title.ilike(f'%{q}%'),
                courses_table.c.description.ilike(f'%{q}%'),
                courses_table.c.skill_requirements.ilike(f'%{q}%')
            )
        )
    if skill_filter:
        query = query.where(courses_table.c.skill_requirements.ilike(f'%{skill_filter}%'))
    if instructor:
        query = query.where(courses_table.c.instructor.ilike(f'%{instructor}%'))

    if sort == 'title':
        query = query.order_by(courses_table.c.title)
    else:
        query = query.order_by(courses_table.c.updated_at.desc())

    with engine.connect() as conn:
        subq = query.subquery()
        total = conn.execute(select(func.count()).select_from(subq)).scalar()
        pages = max(1, (total + limit - 1) // limit) if total else 1

        page_query = query.offset((page - 1) * limit).limit(limit)
        rows = conn.execute(page_query).fetchall()

        result = []
        for course in rows:
            skill_reqs = [s.strip() for s in course.skill_requirements.split(',')] if course.skill_requirements else []
            desc = course.description
            if desc and len(desc) > 150:
                desc = desc[:150] + '...'
            result.append({
                'id': course.id,
                'title': course.title,
                'description': desc,
                'instructor': course.instructor,
                'skill_requirements': skill_reqs
            })

    return jsonify({
        'courses': result,
        'total': total,
        'pages': pages,
        'current_page': page
    })

@app.route('/api/courses/<int:course_id>', methods=['GET'])
@jwt_optional
def get_course_detail(course_id):
    with engine.connect() as conn:
        course_row = conn.execute(select(courses_table).where(courses_table.c.id == course_id)).first()
        if not course_row:
            return jsonify({'error': 'Course not found'}), 404

        skill_reqs = [s.strip() for s in course_row.skill_requirements.split(',')] if course_row.skill_requirements else []
        course_data = {
            'id': course_row.id,
            'title': course_row.title,
            'description': course_row.description,
            'instructor': course_row.instructor,
            'skill_requirements': skill_reqs,
            'created_at': course_row.created_at.isoformat() if course_row.created_at else None
        }

        rel_rows = conn.execute(
            select(courses_table)
            .where(courses_table.c.id != course_id)
            .order_by(courses_table.c.updated_at.desc())
            .limit(4)
        ).fetchall()
        related = [{
            'id': c.id,
            'title': c.title,
            'instructor': c.instructor,
            'skill_requirements': [s.strip() for s in c.skill_requirements.split(',')] if c.skill_requirements else []
        } for c in rel_rows]

        return jsonify({'course': course_data, 'related_courses': related})

# ---------- Recommendation API ----------
@app.route('/api/recommend', methods=['POST'])
@jwt_required
def recommend():
    user_id = request.user_id
    data = request.get_json(silent=True) or {}
    limit = data.get('limit', 10)

    with engine.connect() as conn:
        user_row = conn.execute(select(users_table).where(users_table.c.id == user_id)).first()
        if not user_row:
            return jsonify({'error': 'User not found'}), 404

        skill_rows = conn.execute(
            select(skills_table.c.name, user_skills_table.c.proficiency_level)
            .select_from(user_skills_table.join(skills_table,
                user_skills_table.c.skill_id == skills_table.c.id))
            .where(user_skills_table.c.user_id == user_id)
        ).fetchall()
        user_skills = [{'name': s.name, 'proficiency': s.proficiency_level} for s in skill_rows]

        if 'skills' in data and isinstance(data['skills'], list):
            user_skills = data['skills']

        if not user_skills:
            return jsonify({'recommendations': [], 'message': 'Add skills to get recommendations'}), 200

        user_vec = generate_user_profile_embedding(user_skills)

        rows = conn.execute(
            select(courses_table, course_vectors_table.c.embedding_vector)
            .select_from(courses_table.join(course_vectors_table,
                courses_table.c.id == course_vectors_table.c.course_id))
        ).fetchall()

        scored = []
        for row in rows:
            if row.embedding_vector is None:
                continue
            sim = cosine_sim(user_vec, np.array(row.embedding_vector))
            overlap = []
            if row.skill_requirements:
                course_skills = [s.strip().lower() for s in row.skill_requirements.split(',')]
                for us in user_skills:
                    if us['name'].lower() in course_skills:
                        overlap.append(us['name'])
            explanation = f"Matches your {', '.join(overlap)} skill(s)" if overlap else "Based on your overall skill profile"
            scored.append({
                'course': row,
                'match_score': float(sim),
                'explanation': explanation
            })

        scored.sort(key=lambda x: x['match_score'], reverse=True)
        top = scored[:limit]

        recommendations = []
        for item in top:
            c = item['course']
            skill_reqs = [s.strip() for s in c.skill_requirements.split(',')] if c.skill_requirements else []
            desc = c.description
            if desc and len(desc) > 150:
                desc = desc[:150] + '...'
            recommendations.append({
                'id': c.id,
                'title': c.title,
                'description': desc,
                'instructor': c.instructor,
                'skill_requirements': skill_reqs,
                'match_score': round(item['match_score'], 3),
                'explanation': item['explanation']
            })

        return jsonify({'recommendations': recommendations})

# ---------- Profile Skill Update ----------
@app.route('/api/users/me/skills', methods=['POST'])
@jwt_required
def add_skill():
    user_id = request.user_id
    data = request.get_json()
    skill_name = data.get('name')
    proficiency = data.get('proficiency', 'beginner')

    if not skill_name:
        return jsonify({'error': 'Skill name required'}), 400

    with engine.connect() as conn:
        trans = conn.begin()
        try:
            skill_row = conn.execute(select(skills_table.c.id).where(skills_table.c.name == skill_name)).first()
            if skill_row:
                skill_id = skill_row[0]
            else:
                ins = insert(skills_table).values(name=skill_name, created_at=datetime.utcnow(), updated_at=datetime.utcnow())
                skill_id = conn.execute(ins).inserted_primary_key[0]

            existing = conn.execute(
                select(user_skills_table.c.id).where(
                    user_skills_table.c.user_id == user_id,
                    user_skills_table.c.skill_id == skill_id
                )
            ).first()
            if existing:
                conn.execute(
                    update(user_skills_table).where(user_skills_table.c.id == existing[0])
                    .values(proficiency_level=proficiency, updated_at=datetime.utcnow())
                )
            else:
                conn.execute(
                    insert(user_skills_table).values(
                        user_id=user_id, skill_id=skill_id,
                        proficiency_level=proficiency,
                        created_at=datetime.utcnow(), updated_at=datetime.utcnow()
                    )
                )
            trans.commit()
        except Exception:
            trans.rollback()
            raise
    return jsonify({'message': 'Skill updated'}), 200

@app.route('/api/users/me/skills/<int:skill_id>', methods=['DELETE'])
@jwt_required
def remove_skill(skill_id):
    user_id = request.user_id
    with engine.connect() as conn:
        trans = conn.begin()
        try:
            conn.execute(
                user_skills_table.delete().where(
                    user_skills_table.c.user_id == user_id,
                    user_skills_table.c.skill_id == skill_id
                )
            )
            trans.commit()
        except Exception:
            trans.rollback()
            raise
    return jsonify({'message': 'Skill removed'}), 200

# ---------- Error Handlers ----------
@app.errorhandler(401)
def unauthorized(error):
    return jsonify({'error': 'Unauthorized'}), 401

if __name__ == '__main__':
    app.run(debug=True)
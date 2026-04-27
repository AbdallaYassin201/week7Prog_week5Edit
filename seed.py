from datetime import datetime
from sqlalchemy import insert, select
from werkzeug.security import generate_password_hash
from db import engine
from models import (
    metadata, users_table, skills_table, user_skills_table,
    courses_table, course_vectors_table
)
from ai_service import generate_course_embedding

def seed():
    # Create all tables if they don't exist
    metadata.create_all(engine)

    with engine.connect() as conn:
        trans = conn.begin()
        try:
            # ------ 1. Create default user ------
            # Check if user already exists
            existing_user = conn.execute(
                select(users_table.c.id).where(users_table.c.email == 'test@example.com')
            ).first()

            if not existing_user:
                # Insert user
                user_ins = insert(users_table).values(
                    username='Test User',
                    email='test@example.com',
                    password=generate_password_hash('password123'),
                    phone='+1234567890',
                    age=25,
                    major='Computer Science',
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow()
                )
                user_result = conn.execute(user_ins)
                user_id = user_result.inserted_primary_key[0]

                # Create some skills if they don't exist
                skill_names = ['Python', 'Data Analysis']
                for skill_name in skill_names:
                    # Get or create skill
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

                    # Link user to skill with proficiency
                    conn.execute(
                        insert(user_skills_table).values(
                            user_id=user_id,
                            skill_id=skill_id,
                            proficiency_level='intermediate',
                            created_at=datetime.utcnow(),
                            updated_at=datetime.utcnow()
                        )
                    )
                print("Default user created: test@example.com / password123")
            else:
                print("Default user already exists, skipping.")

            # ------ 2. Seed courses (skipping if already exist) ------
            existing_courses = conn.execute(select(courses_table.c.id)).first()
            if existing_courses:
                print("Courses already exist, skipping course seeding.")
            else:
                courses_data = [
                    {"title": "Introduction to Python", "description": "Learn Python basics, variables, loops, functions", "instructor": "Dr. Smith", "skill_requirements": "Python, Programming"},
                    {"title": "Data Science with Python", "description": "Data analysis, pandas, numpy, machine learning intro", "instructor": "Prof. Johnson", "skill_requirements": "Python, Data Analysis, Machine Learning"},
                    {"title": "Web Development Bootcamp", "description": "HTML, CSS, JavaScript, React, Node.js", "instructor": "Jane Doe", "skill_requirements": "HTML, CSS, JavaScript, React"},
                    {"title": "Machine Learning A-Z", "description": "Supervised and unsupervised learning, deep learning", "instructor": "Andrew Ng", "skill_requirements": "Python, Machine Learning, Statistics"},
                    {"title": "Digital Marketing", "description": "SEO, social media marketing, content strategy", "instructor": "Mike Brown", "skill_requirements": "Marketing, SEO, Content Writing"},
                    {"title": "Graphic Design Masterclass", "description": "Photoshop, Illustrator, design principles", "instructor": "Sarah Connor", "skill_requirements": "Design, Photoshop, Illustrator"},
                    {"title": "Advanced React Patterns", "description": "React hooks, context, performance optimization", "instructor": "Dan Abramov", "skill_requirements": "React, JavaScript, CSS"},
                    {"title": "Cloud Computing with AWS", "description": "EC2, S3, Lambda, CloudFormation", "instructor": "Jeff Barr", "skill_requirements": "AWS, Cloud Computing, Networking"},
                ]

                for c in courses_data:
                    ins = insert(courses_table).values(
                        title=c['title'],
                        description=c['description'],
                        instructor=c['instructor'],
                        skill_requirements=c['skill_requirements'],
                        created_at=datetime.utcnow(),
                        updated_at=datetime.utcnow()
                    )
                    result = conn.execute(ins)
                    course_id = result.inserted_primary_key[0]

                    # Generate embedding
                    class TempCourse:
                        pass
                    tc = TempCourse()
                    tc.title = c['title']
                    tc.description = c['description']
                    tc.skill_requirements = c['skill_requirements']
                    vec = generate_course_embedding(tc)

                    conn.execute(
                        insert(course_vectors_table).values(
                            course_id=course_id,
                            embedding_vector=vec.tolist(),
                            created_at=datetime.utcnow(),
                            updated_at=datetime.utcnow()
                        )
                    )
                print("Courses and embeddings seeded.")

            trans.commit()
            print("Seeding complete.")
        except Exception as e:
            trans.rollback()
            print(f"Error seeding: {e}")

if __name__ == '__main__':
    seed()
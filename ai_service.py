from sentence_transformers import SentenceTransformer
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

model = SentenceTransformer('all-MiniLM-L6-v2')

def get_embedding(text: str):
    return model.encode(text)

def combine_course_fields(course):
    parts = [course.title, course.description or '', course.skill_requirements or '']
    return ' '.join(parts)

def generate_course_embedding(course):
    text = combine_course_fields(course)
    return get_embedding(text)

def generate_user_profile_embedding(user_skills):
    text_parts = []
    for s in user_skills:
        prof = s.get('proficiency', 'beginner')
        weight = {'beginner':0.6, 'intermediate':0.8, 'advanced':1.0}.get(prof, 0.6)
        text_parts.append(f"{s['name']} ({prof})")
    if not text_parts:
        return np.zeros(model.get_sentence_embedding_dimension())
    combined = ' '.join(text_parts)
    return get_embedding(combined)

def cosine_sim(vec1, vec2):
    return cosine_similarity([vec1], [vec2])[0][0]
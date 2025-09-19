from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import json
import random
from datetime import datetime
import google.generativeai as genai
import os
from gtts import gTTS
import io
import base64

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'

json_file_path = os.path.join(os.path.dirname(__file__), 'sample-data.json')
career_data = {}
if os.path.exists(json_file_path):
    try:
        with open(json_file_path, 'r') as f:
            career_data = json.load(f)
    except json.JSONDecodeError as e:
        print(f"Error decoding JSON from file: {e}")
        # Handle the error, maybe load a default empty dictionary
        career_data = {'careers': []}
else:
    print(f"File not found: {json_file_path}")
    career_data = {'careers': []}
# Mock user database (in production, use a real database)
users = {
    'test@example.com': {
        'password': 'password123',
        'name': 'Test User',
        'profile': {
            'skills': ['Python', 'HTML', 'CSS'],
            'interests': ['Technology', 'Design'],
            'education_level': 'Bachelor',
            'personality_type': 'INTP'
        }
    }
}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        name = request.form.get('name')
        
        if email in users:
            return render_template('signup.html', error="Email already exists")
        
        users[email] = {
            'password': password,
            'name': name,
            'profile': {
                'skills': [],
                'interests': [],
                'education_level': '',
                'personality_type': ''
            }
        }
        
        session['user'] = email
        return redirect(url_for('login'))
    
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        if email in users and users[email]['password'] == password:
            session['user'] = email
            return redirect(url_for('profile'))
        
        return render_template('login.html', error="Invalid email or password")
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))
    
    user_email = session['user']
    user_data = users[user_email]
    
    return render_template('dashboard.html', user=user_data)

@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user' not in session:
        return redirect(url_for('login'))
    
    user_email = session['user']
    user_data = users[user_email]
    
    if request.method == 'POST':
        # Update profile data
        user_data['profile']['skills'] = request.form.get('skills', '').split(',')
        user_data['profile']['interests'] = request.form.get('interests', '').split(',')
        user_data['profile']['education_level'] = request.form.get('education_level')
        user_data['profile']['personality_type'] = request.form.get('personality_type')
        
        return redirect(url_for('dashboard'))
    
    return render_template('profile.html', user=user_data)

@app.route('/education-guidance')
def education_guidance():
    if 'user' not in session:
        return redirect(url_for('login'))
    
    user_email = session['user']
    user_data = users[user_email]
    
    return render_template('education-guidance.html', user=user_data)

@app.route('/skill-gap')
def skill_gap():
    if 'user' not in session:
        return redirect(url_for('login'))
    
    user_email = session['user']
    user_data = users[user_email]
    
    return render_template('skill-gap.html', user=user_data)

@app.route('/api/education-pathways', methods=['POST'])
def get_education_pathways():
    career = request.json.get('career')
    pathways = [p for p in career_data['education_pathways'] if p['career'] == career]
    return jsonify(pathways)

@app.route('/api/skill-gap-analysis', methods=['POST'])
def skill_gap_analysis():
    user_skills = request.json.get('skills', [])
    target_career = request.json.get('career')
    
    # Find the target career skills
    career = next((c for c in career_data['careers'] if c['title'] == target_career), None)
    if not career:
        return jsonify({'error': 'Career not found'})
    
    # Calculate missing skills
    missing_skills = [skill for skill in career['required_skills'] if skill not in user_skills]
    
    return jsonify({
        'missing_skills': missing_skills,
        'roadmap': career_data['learning_roadmaps'].get(target_career, [])
    })

@app.route('/api/college-recommendations', methods=['POST'])
def college_recommendations():
    filters = request.json
    colleges = career_data['colleges']
    
    # Apply filters
    if filters.get('location'):
        colleges = [c for c in colleges if filters['location'].lower() in c['location'].lower()]
    if filters.get('max_fee'):
        colleges = [c for c in colleges if c['fee'] <= float(filters['max_fee'])]
    if filters.get('specialization'):
        colleges = [c for c in colleges if filters['specialization'].lower() in c['specializations']]
    
    return jsonify(colleges)
# Configure Gemini API - Use environment variable for security
GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY', 'AIzaSyBSYJvuegJnke0dYYuaEtmBWzgVn3EP-74')
genai.configure(api_key=GEMINI_API_KEY)

# In-memory storage for conversation history
users = {}  # This should be populated with your user data
conversations = {}

@app.route('/ai-speaker')
def ai_speaker():
    if 'user' not in session:
        return redirect(url_for('login'))
    
    user_email = session['user']
    user_data = users.get(user_email, {})
    
    # Initialize conversation history if not exists
    if user_email not in conversations:
        conversations[user_email] = []
    
    return render_template('ai-speaker.html', user=user_data)

@app.route('/api/ai-chat', methods=['POST'])
def ai_chat():
    if 'user' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        user_message = request.json.get('message', '')
        user_email = session['user']
        
        if not user_message:
            return jsonify({'error': 'No message provided'}), 400
        
        # Initialize the Gemini model
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        # Get conversation history
        if user_email not in conversations:
            conversations[user_email] = []
        
        # Create a conversation with context
        conversation_history = '\n'.join(conversations[user_email][-6:])  # Last 3 exchanges
        
        prompt = f"""
        You are CareerPath AI, a helpful career and education advisor. 
        The user is interested in career guidance, education paths, and skill development.
        Provide specific, actionable advice based on the user's questions.
        
        Previous conversation:
        {conversation_history}
        
        User: {user_message}
        
        Assistant:
        """
        
        # Generate response
        response = model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.7,
                max_output_tokens=500,
            )
        )
        
        # Store conversation
        conversations[user_email].append(f"User: {user_message}")
        conversations[user_email].append(f"Assistant: {response.text}")
        
        # Limit conversation history to prevent excessive memory usage
        if len(conversations[user_email]) > 20:
            conversations[user_email] = conversations[user_email][-10:]
        
        return jsonify({'response': response.text})
    
    except Exception as e:
        print(f"Error with Gemini API: {e}")
        # Fallback responses if Gemini fails
        user_message = request.json.get('message', '').lower()
        
        if 'career' in user_message or 'job' in user_message:
            return jsonify({'response': "I can help you explore career options based on your skills and interests. Would you like to take our career assessment?"})
        elif 'education' in user_message or 'course' in user_message or 'degree' in user_message:
            return jsonify({'response': "I can recommend courses and educational paths. What field are you interested in?"})
        elif 'skill' in user_message or 'learn' in user_message:
            return jsonify({'response': "I can analyze your skill gaps and create a learning roadmap. Which career are you targeting?"})
        elif 'college' in user_message or 'university' in user_message:
            return jsonify({'response': "I can help you find colleges based on your preferences. What's your budget and preferred location?"})
        elif 'hello' in user_message or 'hi' in user_message or 'hey' in user_message:
            return jsonify({'response': "Hello! I'm your CareerPath assistant. How can I help you with your career and education journey?"})
        else:
            return jsonify({'response': "I'm here to help with your career and education decisions. You can ask me about career recommendations, education paths, skill development, or college search."})

@app.route('/api/text-to-speech', methods=['POST'])
def text_to_speech():
    if 'user' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        text = request.json.get('text', '')
        
        if not text:
            return jsonify({'error': 'No text provided'}), 400
        
        # Create text-to-speech using gTTS
        tts = gTTS(text=text, lang='en', slow=False)
        
        # Save to bytes buffer
        audio_buffer = io.BytesIO()
        tts.write_to_fp(audio_buffer)
        audio_buffer.seek(0)
        
        # Encode audio to base64 for sending to frontend
        audio_base64 = base64.b64encode(audio_buffer.read()).decode('utf-8')
        
        return jsonify({'audio': audio_base64})
    
    except Exception as e:
        print(f"Error with text-to-speech: {e}")
        return jsonify({'error': 'Failed to generate speech'}), 500

# carrer recommedition
career_data = {
    'careers': [
        {
            'title': 'Data Scientist',
            'description': 'Analyze and interpret complex data to help organizations make better decisions.',
            'salary': '$120,000',
            'growth': '31% (Much faster than average)',
            'interests': ['Technology', 'Analytics', 'Mathematics', 'Research'],
            'skills': ['Python', 'Statistics', 'Machine Learning', 'Data Visualization'],
            'education': "Bachelor's in Computer Science, Statistics, or related field"
        },
        {
            'title': 'Software Developer',
            'description': 'Create applications and systems that run on computers and other devices.',
            'salary': '$110,000',
            'growth': '22% (Much faster than average)',
            'interests': ['Technology', 'Problem Solving', 'Creativity', 'Innovation'],
            'skills': ['Programming', 'Algorithms', 'Software Design', 'Testing'],
            'education': "Bachelor's in Computer Science or Software Engineering"
        },
        {
            'title': 'UX Designer',
            'description': 'Create satisfying and compelling experiences for users of a product.',
            'salary': '$95,000',
            'growth': '13% (Faster than average)',
            'interests': ['Design', 'Creativity', 'Psychology', 'Technology'],
            'skills': ['User Research', 'Wireframing', 'Prototyping', 'UI Design'],
            'education': "Bachelor's in Design, HCI, or related field"
        },
        {
            'title': 'Cybersecurity Analyst',
            'description': 'Protect computer systems and networks from cyber threats and attacks.',
            'salary': '$103,000',
            'growth': '33% (Much faster than average)',
            'interests': ['Technology', 'Security', 'Problem Solving', 'Analytics'],
            'skills': ['Network Security', 'Ethical Hacking', 'Risk Assessment', 'Incident Response'],
            'education': "Bachelor's in Cybersecurity, Computer Science, or related field"
        },
        {
            'title': 'Digital Marketing Specialist',
            'description': 'Promote products and services through digital channels and platforms.',
            'salary': '$65,000',
            'growth': '10% (Faster than average)',
            'interests': ['Marketing', 'Creativity', 'Analytics', 'Communication'],
            'skills': ['SEO', 'Content Marketing', 'Social Media', 'Data Analysis'],
            'education': "Bachelor's in Marketing, Communications, or related field"
        },
        {
            'title': 'Environmental Scientist',
            'description': 'Study the environment and develop solutions to environmental problems.',
            'salary': '$76,000',
            'growth': '8% (Faster than average)',
            'interests': ['Environment', 'Science', 'Research', 'Nature'],
            'skills': ['Data Collection', 'Analysis', 'Fieldwork', 'Report Writing'],
            'education': "Bachelor's in Environmental Science, Biology, or related field"
        }
    ]
}

# Mock user database
users = {
    'test@example.com': {
        'password': 'password123',
        'name': 'Test User',
        'profile': {
            'skills': ['Python', 'HTML', 'CSS'],
            'interests': ['Technology', 'Design', 'Analytics'],
            'education_level': 'Bachelor',
            'personality_type': 'INTP'
        }
    }
}

@app.route('/career-recommendations')
def career_recommendations():
    if 'user' not in session:
        return redirect(url_for('login'))
    
    user_email = session['user']
    user_data = users[user_email]
    
    # Get personalized recommendations based on user interests
    user_interests = user_data['profile'].get('interests', [])
    recommended_careers = get_personalized_recommendations(user_interests)
    
    return render_template('career-recommendations.html', 
                         user=user_data, 
                         recommended_careers=recommended_careers)

@app.route('/api/get-career-recommendations', methods=['POST'])
def get_career_recommendations_api():
    if 'user' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    user_email = session['user']
    user_data = users[user_email]
    user_interests = user_data['profile'].get('interests', [])
    
    recommended_careers = get_personalized_recommendations(user_interests)
    return jsonify(recommended_careers)

@app.route('/api/update-interests', methods=['POST'])
def update_interests():
    if 'user' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    user_email = session['user']
    interests = request.json.get('interests', [])
    
    if user_email in users:
        users[user_email]['profile']['interests'] = interests
    
    return jsonify({'success': True, 'message': 'Interests updated successfully'})

def get_personalized_recommendations(user_interests):
    """Get career recommendations based on user interests"""
    if not user_interests:
        # Return random careers if no interests are specified
        return random.sample(career_data['careers'], min(3, len(career_data['careers'])))
    
    scored_careers = []
    
    for career in career_data['careers']:
        score = 0
        # Calculate match score based on shared interests
        shared_interests = set(user_interests) & set(career['interests'])
        score = len(shared_interests) * 25  # 25 points per matching interest
        
        # Add some randomness for variety (0-15 points)
        score += random.randint(0, 15)
        
        # Ensure score doesn't exceed 100
        score = min(score, 100)
        
        scored_careers.append({
            **career,
            'match_score': score
        })
    
    # Sort by match score (highest first) and return top 3
    scored_careers.sort(key=lambda x: x['match_score'], reverse=True)
    return scored_careers[:3]

# collge finder 
# College data
college_data = [
    {
        'id': 1,
        'name': 'Stanford University',
        'location': 'Stanford, California, USA',
        'tuition': 55000,
        'acceptance_rate': 4,
        'graduation_rate': 94,
        'student_faculty_ratio': '5:1',
        'avg_sat': 1500,
        'specializations': ['Computer Science', 'Engineering', 'Business', 'Medicine'],
        'rank': 1,
        'image': 'stanford.jpg'
    },
    {
        'id': 2,
        'name': 'Massachusetts Institute of Technology',
        'location': 'Cambridge, Massachusetts, USA',
        'tuition': 53000,
        'acceptance_rate': 7,
        'graduation_rate': 93,
        'student_faculty_ratio': '3:1',
        'avg_sat': 1530,
        'specializations': ['Engineering', 'Computer Science', 'Physics', 'Mathematics'],
        'rank': 2,
        'image': 'mit.jpg'
    },
    {
        'id': 3,
        'name': 'University of California, Berkeley',
        'location': 'Berkeley, California, USA',
        'tuition': 44000,
        'acceptance_rate': 17,
        'graduation_rate': 91,
        'student_faculty_ratio': '20:1',
        'avg_sat': 1420,
        'specializations': ['Computer Science', 'Business', 'Economics', 'Environmental Science'],
        'rank': 3,
        'image': 'berkeley.jpg'
    },
    {
        'id': 4,
        'name': 'California Institute of Technology',
        'location': 'Pasadena, California, USA',
        'tuition': 56000,
        'acceptance_rate': 6,
        'graduation_rate': 92,
        'student_faculty_ratio': '3:1',
        'avg_sat': 1540,
        'specializations': ['Physics', 'Engineering', 'Chemistry', 'Mathematics'],
        'rank': 4,
        'image': 'caltech.jpg'
    },
    {
        'id': 5,
        'name': 'University of Texas at Austin',
        'location': 'Austin, Texas, USA',
        'tuition': 38000,
        'acceptance_rate': 32,
        'graduation_rate': 83,
        'student_faculty_ratio': '18:1',
        'avg_sat': 1350,
        'specializations': ['Engineering', 'Business', 'Computer Science', 'Petroleum Engineering'],
        'rank': 5,
        'image': 'utexas.jpg'
    },
    {
        'id': 6,
        'name': 'Georgia Institute of Technology',
        'location': 'Atlanta, Georgia, USA',
        'tuition': 33000,
        'acceptance_rate': 21,
        'graduation_rate': 87,
        'student_faculty_ratio': '19:1',
        'avg_sat': 1390,
        'specializations': ['Engineering', 'Computer Science', 'Architecture', 'Business'],
        'rank': 6,
        'image': 'gatech.jpg'
    },
    {
        'id': 7,
        'name': 'University of Michigan',
        'location': 'Ann Arbor, Michigan, USA',
        'tuition': 52000,
        'acceptance_rate': 26,
        'graduation_rate': 92,
        'student_faculty_ratio': '15:1',
        'avg_sat': 1430,
        'specializations': ['Engineering', 'Business', 'Medicine', 'Law'],
        'rank': 7,
        'image': 'michigan.jpg'
    },
    {
        'id': 8,
        'name': 'University of Washington',
        'location': 'Seattle, Washington, USA',
        'tuition': 37000,
        'acceptance_rate': 53,
        'graduation_rate': 84,
        'student_faculty_ratio': '19:1',
        'avg_sat': 1340,
        'specializations': ['Computer Science', 'Engineering', 'Medicine', 'Business'],
        'rank': 8,
        'image': 'uwashington.jpg'
    }
]

@app.route('/college-finder')
def college_finder():
    if 'user' not in session:
        return redirect(url_for('login'))
    
    user_email = session['user']
    user_data = users[user_email]
    
    return render_template('college-finder.html', user=user_data)

@app.route('/api/search-colleges', methods=['POST'])
def search_colleges():
    if 'user' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        filters = request.json
        field_of_study = filters.get('field', '').lower()
        location = filters.get('location', '').lower()
        max_tuition = filters.get('max_tuition')
        degree_level = filters.get('degree_level', '')
        
        filtered_colleges = []
        
        for college in college_data:
            # Filter by field of study
            if field_of_study:
                field_match = any(field_of_study in spec.lower() for spec in college['specializations'])
                if not field_match:
                    continue
            
            # Filter by location
            if location and location not in college['location'].lower():
                continue
            
            # Filter by tuition
            if max_tuition and college['tuition'] > int(max_tuition):
                continue
            
            # For degree level, we'll assume all colleges offer bachelor's degrees
            # You could expand this with actual degree level data
            
            filtered_colleges.append(college)
        
        # Sort by rank
        filtered_colleges.sort(key=lambda x: x['rank'])
        
        return jsonify(filtered_colleges)
    
    except Exception as e:
        print(f"Error searching colleges: {e}")
        return jsonify({'error': 'Failed to search colleges'}), 500

@app.route('/api/get-college-details/<int:college_id>')
def get_college_details(college_id):
    if 'user' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    college = next((c for c in college_data if c['id'] == college_id), None)
    
    if college:
        return jsonify(college)
    else:
        return jsonify({'error': 'College not found'}), 404


if __name__ == '__main__':
    app.run(debug=True)
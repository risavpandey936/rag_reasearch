import os
import re
import faiss
import numpy as np
import fitz  # PyMuPDF
from datetime import datetime
from flask import Flask, request, jsonify, render_template, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from dotenv import load_dotenv
from groq import Groq
from sentence_transformers import SentenceTransformer

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', '5791628bb0b13ce0c676dfde280ba245')

# Database configuration - supports both PostgreSQL (Render) and SQLite (local)
database_url = os.getenv('DATABASE_URL', 'sqlite:///site.db')
# Render uses postgres:// but SQLAlchemy needs postgresql://
if database_url.startswith('postgres://'):
    database_url = database_url.replace('postgres://', 'postgresql://', 1)
app.config['SQLALCHEMY_DATABASE_URI'] = database_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize Extensions
db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'

# Configuration
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# Initialize AI Models
try:
    if not GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY not found in .env file")
    client = Groq(api_key=GROQ_API_KEY)
    embed_model = SentenceTransformer("all-MiniLM-L6-v2")
    print("AI Models initialized successfully.")
except Exception as e:
    print(f"CRITICAL ERROR initializing models: {e}")
    client = None
    embed_model = None

# Global state (Still global for this iteration, but secured behind auth)
documents = []  
index = None    
current_filename = ""

# -----------------------------
# Database Models
# -----------------------------
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(20), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    image_file = db.Column(db.String(20), nullable=False, default='default.jpg')
    password = db.Column(db.String(60), nullable=False)
    date_created = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    def __repr__(self):
        return f"User('{self.username}', '{self.email}')"

# -----------------------------
# Helper Functions
# -----------------------------
def clean_text(text):
    text = text.replace('\0', '')
    text = re.sub(r'\n\s*\n', '\n\n', text)
    return text

def semantic_chunking(text, chunk_size=1000, overlap=200):
    if not text:
        return []
    sentences = re.split(r'(?<=[.!?])\s+', text)
    chunks = []
    current_chunk = []
    current_length = 0
    
    for sentence in sentences:
        sentence_len = len(sentence)
        if current_length + sentence_len > chunk_size:
            chunk_text = " ".join(current_chunk)
            chunks.append(chunk_text)
            overlap_buffer = []
            overlap_len = 0
            for s in reversed(current_chunk):
                if overlap_len + len(s) < overlap:
                    overlap_buffer.insert(0, s)
                    overlap_len += len(s)
                else:
                    break
            current_chunk = overlap_buffer + [sentence]
            current_length = overlap_len + sentence_len
        else:
            current_chunk.append(sentence)
            current_length += sentence_len
            
    if current_chunk:
        chunks.append(" ".join(current_chunk))
    return chunks

def process_pdf(filepath):
    global documents, index, current_filename
    try:
        doc = fitz.open(filepath)
        full_text = ""
        for page in doc:
            full_text += page.get_text() + "\n"
        full_text = clean_text(full_text)
        new_documents = semantic_chunking(full_text)
        
        if not new_documents:
            return False, "No text content found in PDF."

        embeddings = embed_model.encode(new_documents)
        embeddings = np.array(embeddings).astype("float32")

        dimension = embeddings.shape[1]
        new_index = faiss.IndexFlatL2(dimension)
        new_index.add(embeddings)
        
        documents = new_documents
        index = new_index
        current_filename = os.path.basename(filepath)
        return True, f"Processed {len(documents)} chunks from {current_filename}"
    except Exception as e:
        return False, str(e)

# -----------------------------
# Routes
# -----------------------------
@app.route("/")
@login_required
def home():
    return render_template("index.html")

@app.route("/register", methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        
        # Simple Validation
        if User.query.filter_by(username=username).first():
            flash('Username already exists.', 'danger')
            return redirect(url_for('register'))
        if User.query.filter_by(email=email).first():
            flash('Email already exists.', 'danger')
            return redirect(url_for('register'))
            
        hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
        user = User(username=username, email=email, password=hashed_password)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash('Account created! Welcome to Research AI.', 'success')
        return redirect(url_for('profile'))
        
    return render_template('register.html')

@app.route("/login", methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
        
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = User.query.filter_by(email=email).first()
        if user and bcrypt.check_password_hash(user.password, password):
            login_user(user)
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('home'))
        else:
            flash('Login unsuccessful. Please check email and password.', 'danger')
            
    return render_template('login.html')

@app.route("/logout")
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route("/profile")
@login_required
def profile():
    return render_template('profile.html')

@app.route("/upload", methods=["POST"])
@login_required
def upload_pdf():
    if "file" not in request.files:
        return jsonify({"error": "No file part"}), 400
    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No selected file"}), 400
    
    filepath = os.path.join(UPLOAD_FOLDER, file.filename)
    try:
        file.save(filepath)
    except Exception as e:
        return jsonify({"error": f"Failed to save file: {str(e)}"}), 500
    
    success, msg = process_pdf(filepath)
    if success:
        return jsonify({"message": msg})
    else:
        return jsonify({"error": msg}), 500

@app.route("/chat", methods=["POST"])
@login_required
def chat():
    global index, documents
    if index is None or not documents:
        return jsonify({"error": "Please upload a PDF first."}), 400
    
    data = request.json
    question = data.get("question", "")
    if not question:
        return jsonify({"error": "Empty question"}), 400

    try:
        query_embedding = embed_model.encode([question])
        query_embedding = np.array(query_embedding).astype("float32")
        
        k = 6
        distances, indices = index.search(query_embedding, k)
        
        retrieved_chunks = []
        for i in indices[0]:
            if i < len(documents) and i >= 0:
                retrieved_chunks.append(documents[i])
        
        if not retrieved_chunks:
            return jsonify({"answer": "I couldn't find any relevant information in the document."})

        context_text = "\n\n---\n\n".join(retrieved_chunks)
        
        system_prompt = """You are a helpful research assistant. 
        Answer based on the context provided. If the answer is not in the context, say so.
        """
        user_prompt = f"""
        Context ({current_filename}):
        {context_text}

        Question: {question}
        
        Answer:
        """

        chat_completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            model="llama-3.3-70b-versatile",
            temperature=0.2,
            max_tokens=1500,
        )
        answer = chat_completion.choices[0].message.content
        return jsonify({"answer": answer})
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        print("Database initialized.")
    
    port = int(os.getenv("PORT", 5000))
    print(f"Starting server on port {port}")
    app.run(host='0.0.0.0', port=port, debug=False)

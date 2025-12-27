from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
import os
import anthropic

load_dotenv()

app = Flask(__name__)
CORS(app)

# Configure Anthropic Claude
client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

@app.route('/')
def home():
    return jsonify({
        "message": "Physical AI Textbook RAG API",
        "status": "running",
        "using": "Anthropic Claude"
    })

@app.route('/health')
def health():
    return jsonify({"status": "healthy"})

@app.route('/chat', methods=['POST'])
def chat():
    data = request.json
    message = data.get('message', '')
    
    if not message:
        return jsonify({"error": "No message provided"}), 400
    
    try:
        # Use Claude API
        response = client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=1000,
            system="""You are a helpful AI assistant for the Physical AI & Humanoid Robotics textbook. 
            
Answer questions about:
- Physical AI and embodied intelligence
- Sensors and perception (cameras, LIDAR, IMU, tactile sensors)
- ROS 2 (nodes, topics, services, messages, packages)
- Simulation (Gazebo, Unity, digital twins, sim-to-real)
- NVIDIA Isaac (Isaac Sim, Isaac ROS, Nav2, perception)
- Vision-Language-Action models (VLA, LLMs for robotics, multimodal AI)

Provide clear, concise, educational answers suitable for university students learning robotics.""",
            messages=[
                {"role": "user", "content": message}
            ]
        )
        
        answer = response.content[0].text
        
        return jsonify({
            "response": answer,
            "sources": []
        })
        
    except Exception as e:
        print(f"Chat error: {e}")
        return jsonify({
            "response": f"I'm having trouble processing that. Error: {str(e)}",
            "sources": []
        })

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8000))
    print("🚀 Starting Physical AI Textbook API...")
    print("✅ Using Anthropic Claude")
    print("✅ API Ready!")
    app.run(host='0.0.0.0', port=port, debug=False)
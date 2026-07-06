# Enterprise Knowledge Assistant

A comprehensive enterprise knowledge management system built with Streamlit, LlamaIndex, ChromaDB, and Google Gemini AI.

## 🏢 Overview

The Enterprise Knowledge Assistant is a production-ready application that combines RAG (Retrieval-Augmented Generation), multi-agent AI systems, and enterprise data management to provide intelligent answers to business questions.

## ✨ Features

### 🔍 **Intelligent Query Routing**
- Automatically routes questions to appropriate handlers
- Supports policy, employee, analytics, compliance, and mixed queries
- Smart classification with confidence scoring

### 🤖 **Multi-Agent AI System**
- **Retriever Agent**: Finds relevant information efficiently  
- **Policy Expert Agent**: Specialized in enterprise policies
- **Compliance Agent**: Handles regulatory and risk management
- **Analytics Agent**: Processes data and generates insights
- **Executive Summary Agent**: Creates clear, actionable summaries

### 🗄️ **Hybrid RAG System**
- ChromaDB vector search for semantic similarity
- BM25 keyword search for exact matches
- Combined ranking and deduplication
- Persistent vector storage

### 📊 **Enterprise Data Management**
- SQLite database with employee, department, project, and ticket data
- CRUD operations and custom SQL queries
- Audit logging and query history
- Sample data included

### 📈 **Analytics & Visualization**
- Interactive dashboards with Plotly charts
- Key performance indicators (KPIs)
- Business intelligence insights
- Data export capabilities

### 📤 **Document Processing**
- Multi-format support (PDF, DOCX, TXT, CSV)
- Configurable chunking with LlamaIndex
- Batch processing and progress tracking
- Automatic indexing and embedding generation

## 🛠️ Tech Stack

- **Frontend**: Streamlit
- **LLM**: Google Gemini 2.5 Flash
- **Embeddings**: SentenceTransformers (all-MiniLM-L6-v2)
- **Vector Database**: ChromaDB
- **Keyword Search**: BM25 (rank-bm25)
- **Agents**: CrewAI
- **Document Processing**: LlamaIndex
- **Database**: SQLite
- **Charts**: Plotly
- **Containerization**: Docker

## 🚀 Quick Start

### Prerequisites

- Python 3.12+
- Google API Key (for Gemini)
- Git

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd enterprise_knowledge_assistant
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env and add your Google API key
   ```

4. **Run the application**
   ```bash
   streamlit run app.py
   ```

5. **Access the application**
   Open http://localhost:8501 in your browser

## ⚙️ Configuration

### Environment Variables

Create a `.env` file with the following variables:

```env
# Google Gemini Configuration
GOOGLE_API_KEY=your_google_api_key_here

# Embedding Configuration  
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
EMBEDDING_BATCH_SIZE=32

# Chunking Configuration
CHUNK_SIZE=512
CHUNK_OVERLAP=50

# Retrieval Configuration
TOP_K=5

# ChromaDB Configuration
CHROMA_COLLECTION_NAME=enterprise_knowledge

# Gemini Model Configuration
GEMINI_MODEL=gemini-2.5-flash

# CrewAI Configuration
CREWAI_VERBOSE=False

# Logging Configuration
LOG_LEVEL=INFO
```

### Google API Key Setup

1. Go to [Google AI Studio](https://aistudio.google.com/)
2. Create a new project or select existing one
3. Generate an API key
4. Add the API key to your `.env` file

## 📂 Project Structure

```
enterprise_knowledge_assistant/
├── app.py                          # Main Streamlit application
├── requirements.txt                # Python dependencies
├── Dockerfile                      # Docker configuration
├── .env.example                   # Environment variables template
├── data/                          # Document storage
├── uploads/                       # Uploaded files
├── chroma_db/                     # ChromaDB persistence
├── sqlite/                        # SQLite database
├── src/                           # Source code
│   ├── config/                    # Configuration management
│   ├── ingestion/                 # Document ingestion
│   ├── chunking/                  # Text chunking
│   ├── embeddings/                # Embedding generation
│   ├── vectorstore/               # ChromaDB operations
│   ├── retrieval/                 # Hybrid retrieval
│   ├── hybrid_rag/                # RAG system
│   ├── agents/                    # CrewAI agents
│   ├── database/                  # SQLite operations
│   └── utils/                     # Query routing & utilities
└── pages/                         # Streamlit pages
    ├── Upload_Documents.py        # Document upload
    ├── Enterprise_Chat.py         # Chat interface
    ├── Analytics.py               # Analytics dashboard
    └── Admin.py                   # System administration
```

## 🎯 Usage Guide

### 1. **Document Upload**
- Navigate to "Upload Documents"
- Select PDF, DOCX, TXT, or CSV files
- Configure chunk size and overlap
- Process documents to add them to the knowledge base

### 2. **Enterprise Chat**
- Ask natural language questions
- System automatically routes queries to appropriate handlers
- Get answers with source citations and reasoning

### 3. **Analytics Dashboard**
- View key performance indicators
- Explore interactive charts and visualizations
- Analyze employee, project, and ticket data
- Export reports and data

### 4. **System Administration**
- Monitor system status and health
- Manage vector store and database
- View audit logs and query history
- Configure system settings

## 💬 Sample Questions

### Policy Questions
- "What is the cybersecurity policy?"
- "What are the requirements for password management?"
- "Explain the data privacy guidelines"

### Employee Questions  
- "How many employees work in IT?"
- "Who is the manager of the Finance department?"
- "Show me all employees in Marketing"

### Analytics Questions
- "Generate a report on project status"
- "What are the key performance metrics?"
- "Show employee distribution by department"

### Compliance Questions
- "What are our regulatory requirements?"
- "Explain the audit procedures"
- "What compliance risks should we monitor?"

## 🐳 Docker Deployment

### Build and Run

```bash
# Build the Docker image
docker build -t enterprise-knowledge-assistant .

# Run the container
docker run -p 8501:8501 \
  -e GOOGLE_API_KEY=your_api_key \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/sqlite:/app/sqlite \
  -v $(pwd)/chroma_db:/app/chroma_db \
  enterprise-knowledge-assistant
```

### Docker Compose (Recommended)

```yaml
version: '3.8'
services:
  enterprise-ka:
    build: .
    ports:
      - "8501:8501"
    environment:
      - GOOGLE_API_KEY=${GOOGLE_API_KEY}
    volumes:
      - ./data:/app/data
      - ./sqlite:/app/sqlite
      - ./chroma_db:/app/chroma_db
      - ./uploads:/app/uploads
    restart: unless-stopped
```

## 🔧 Advanced Configuration

### Chunking Strategy
- **Small chunks (256-512)**: Better for specific facts and detailed questions
- **Large chunks (512-1024)**: Better for context and comprehensive answers
- **Overlap**: Maintains context between chunks (recommended: 50-100)

### Embedding Models
- **all-MiniLM-L6-v2**: Fast, good quality (default)
- **all-mpnet-base-v2**: Higher quality, slower
- **multilingual**: For non-English documents

### Retrieval Configuration
- **Top-K**: Number of documents to retrieve (default: 5)
- **Vector Weight**: Importance of semantic search (default: 0.7)
- **BM25 Weight**: Importance of keyword search (default: 0.3)

## 🚨 Troubleshooting

### Common Issues

1. **API Key Error**
   - Ensure Google API key is correctly set in `.env`
   - Check API key has Gemini access enabled

2. **Memory Issues**
   - Reduce batch size for embeddings
   - Process documents in smaller batches
   - Monitor system memory usage

3. **Slow Performance**
   - Optimize chunk size and overlap
   - Use faster embedding models
   - Consider hardware upgrade

4. **Database Errors**
   - Check SQLite file permissions
   - Ensure sufficient disk space
   - Verify database integrity

### Performance Optimization

- Enable embedding caching for faster repeated queries
- Use persistent ChromaDB for vector storage
- Configure appropriate batch sizes
- Monitor and optimize query patterns

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- **LlamaIndex** for document processing and RAG framework
- **ChromaDB** for vector storage and similarity search
- **Google AI** for Gemini language model
- **CrewAI** for multi-agent coordination
- **Streamlit** for the web interface
- **SentenceTransformers** for embeddings

## 📞 Support

For questions, issues, or contributions, please:

1. Check the troubleshooting section
2. Search existing GitHub issues
3. Create a new issue with detailed information
4. Join our community discussions

---

**Built with ❤️ for enterprise knowledge management**
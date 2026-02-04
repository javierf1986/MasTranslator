# MasTranslator 🌐📄

AI-powered document translation system that translates PDFs (including image-based PDFs) while preserving layout, formatting, and styles using local LLMs.

## Features

- **Local LLM Processing**: Uses Ollama with Qwen2.5 or Mistral for translation (runs on 6GB VRAM)
- **PDF Support**: Handles both text-based and image-based (scanned) PDFs
- **OCR Integration**: EasyOCR for text extraction from images
- **Layout Preservation**: Maintains original document structure and formatting
- **Overlay Rendering**: Translates text on new layers with backgrounds to prevent overlap
- **LangGraph Workflow**: Intelligent orchestration of translation pipeline
- **Web UI**: Simple drag-and-drop interface with real-time progress tracking
- **Multi-language**: Supports 100+ languages

## Architecture

```
┌─────────────┐
│  Frontend   │ React UI with file upload
└──────┬──────┘
       │
┌──────▼──────┐
│  FastAPI    │ REST API endpoints
└──────┬──────┘
       │
┌──────▼──────────────────────┐
│  LangGraph Workflow         │
│  ┌─────────────────────┐   │
│  │ 1. PDF Parse        │   │
│  │ 2. Text Extract/OCR │   │
│  │ 3. Translate (LLM)  │   │
│  │ 4. Layout Rebuild   │   │
│  │ 5. PDF Generate     │   │
│  └─────────────────────┘   │
└─────────────────────────────┘
       │
┌──────▼──────┐
│   Ollama    │ Local LLM (Qwen2.5/Mistral)
└─────────────┘
```

## Prerequisites

- Python 3.10+
- Node.js 18+ (for frontend)
- Docker & Docker Compose
- NVIDIA GPU with 6GB+ VRAM (RTX 4070 or better)
- CUDA 11.8+ (for GPU acceleration)

## Quick Start with Docker

```bash
# Clone and navigate
cd MasTranslator

# Start all services (Ollama + Backend + Frontend)
docker-compose up -d

# Pull the LLM model (first time only)
docker exec mastranslator-ollama ollama pull qwen2.5:14b-instruct-q4_K_M

# Access the app
# Frontend: http://localhost:3000
# API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

## Manual Installation

### 1. Install Ollama

```bash
# Windows (PowerShell)
winget install Ollama.Ollama

# Or download from https://ollama.ai
```

### 2. Pull LLM Model

```bash
# Recommended: Qwen2.5 14B (quantized for 6GB VRAM)
ollama pull qwen2.5:14b-instruct-q4_K_M

# Alternative: Mistral NeMo 12B
ollama pull mistral-nemo:12b-instruct-2407-q4_K_M
```

### 3. Backend Setup

```bash
# Create virtual environment
python -m venv venv
.\venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Configure settings
cp .env.example .env
# Edit .env with your settings

# Run backend
python backend/main.py
```

### 4. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

## Configuration

Edit `config.yaml` for application settings:

```yaml
llm:
  provider: ollama
  model: qwen2.5:14b-instruct-q4_K_M
  base_url: http://localhost:11434
  
pdf:
  max_file_size: 50  # MB
  supported_formats: [pdf]
  
ocr:
  engine: easyocr
  languages: [en, es, fr, de, zh, ja, ko]
  gpu: true
  
translation:
  chunk_size: 500  # characters
  preserve_formatting: true
  batch_size: 10
```

## Usage

### Web Interface

1. Open http://localhost:3000
2. Upload your PDF file (drag & drop or click)
3. Select source and target languages
4. Click "Translate"
5. Download translated PDF when complete

### API Usage

```python
import requests

# Upload and translate
with open('document.pdf', 'rb') as f:
    response = requests.post(
        'http://localhost:8000/api/translate',
        files={'file': f},
        data={
            'source_lang': 'en',
            'target_lang': 'es'
        }
    )

# Get result
result = response.json()
translated_pdf_url = result['output_url']
```

## Supported Languages

English (en), Spanish (es), French (fr), German (de), Italian (it), Portuguese (pt), Russian (ru), Chinese (zh), Japanese (ja), Korean (ko), Arabic (ar), Hindi (hi), Turkish (tr), Polish (pl), Dutch (nl), Swedish (sv), and 80+ more...

## Project Structure

```
MasTranslator/
├── backend/
│   ├── api/              # FastAPI routes
│   ├── services/         # Core services (LLM, PDF, OCR)
│   ├── graph/           # LangGraph workflow
│   ├── models/          # Data models
│   ├── utils/           # Helper functions
│   └── main.py          # Application entry
├── frontend/
│   ├── src/
│   │   ├── components/  # React components
│   │   ├── pages/       # Page components
│   │   └── App.jsx      # Main app
│   └── package.json
├── uploads/             # Temporary file storage
├── outputs/             # Generated PDFs
├── config.yaml          # Application config
├── .env.example         # Environment template
├── requirements.txt     # Python dependencies
├── docker-compose.yml   # Docker orchestration
└── README.md
```

## Performance

- **Text PDFs**: ~5-10 pages/minute
- **Image PDFs**: ~2-5 pages/minute (OCR overhead)
- **Memory**: ~6-8GB RAM, 6GB VRAM
- **GPU Acceleration**: 3-5x faster with CUDA

## Troubleshooting

### Ollama Connection Issues

```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# Restart Ollama service
# Windows: Restart from system tray
# Linux: systemctl restart ollama
```

### Out of Memory (OOM)

- Use smaller model: `ollama pull qwen2.5:7b-instruct-q4_K_M`
- Reduce batch size in config.yaml
- Process fewer pages at once

### OCR Not Working

```bash
# Install system dependencies
# Windows: Usually works out of box
# Linux: sudo apt-get install tesseract-ocr
```

## Development

```bash
# Run tests
pytest tests/

# Format code
black backend/
isort backend/

# Lint
pylint backend/
```

## Roadmap

- [ ] Support for DOCX, PPTX formats
- [ ] Batch processing multiple files
- [ ] Custom glossary/terminology
- [ ] Translation memory
- [ ] Quality scoring
- [ ] Multi-model support (GPT-4, Claude via API)
- [ ] Mobile app

## Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## License

MIT License - see LICENSE file for details

## Credits

- **LangGraph**: Workflow orchestration
- **Ollama**: Local LLM infrastructure
- **EasyOCR**: Text recognition
- **PyMuPDF**: PDF processing
- **FastAPI**: Backend framework
- **React**: Frontend UI

## Support

- GitHub Issues: For bugs and features
- Discussions: For questions and help

---

Built with ❤️ for seamless document translation

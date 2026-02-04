import React, { useState } from 'react';
import FileUpload from './components/FileUpload';
import LanguageSelector from './components/LanguageSelector';
import TranslationProgress from './components/TranslationProgress';
import './App.css';

function App() {
  const [file, setFile] = useState(null);
  const [sourceLang, setSourceLang] = useState('en');
  const [targetLang, setTargetLang] = useState('es');
  const [jobId, setJobId] = useState(null);
  const [isTranslating, setIsTranslating] = useState(false);

  const handleFileSelect = (selectedFile) => {
    setFile(selectedFile);
    setJobId(null);
  };

  const handleTranslate = async () => {
    if (!file) {
      alert('Please select a file first');
      return;
    }

    setIsTranslating(true);

    const formData = new FormData();
    formData.append('file', file);
    formData.append('source_lang', sourceLang);
    formData.append('target_lang', targetLang);
    formData.append('preserve_formatting', 'true');
    formData.append('enable_ocr', 'true');

    try {
      const response = await fetch('/api/translate', {
        method: 'POST',
        body: formData,
      });

      const data = await response.json();
      
      if (response.ok) {
        setJobId(data.job_id);
      } else {
        alert(`Error: ${data.detail || 'Translation failed'}`);
        setIsTranslating(false);
      }
    } catch (error) {
      alert(`Error: ${error.message}`);
      setIsTranslating(false);
    }
  };

  const handleReset = () => {
    setFile(null);
    setJobId(null);
    setIsTranslating(false);
  };

  return (
    <div className="App">
      <header className="App-header">
        <h1>🌐 MasTranslator</h1>
        <p>AI-Powered Document Translation</p>
      </header>

      <main className="App-main">
        {!jobId ? (
          <div className="upload-section">
            <FileUpload onFileSelect={handleFileSelect} selectedFile={file} />
            
            <LanguageSelector
              sourceLang={sourceLang}
              targetLang={targetLang}
              onSourceChange={setSourceLang}
              onTargetChange={setTargetLang}
            />

            <button
              className="translate-button"
              onClick={handleTranslate}
              disabled={!file || isTranslating}
            >
              {isTranslating ? 'Starting...' : 'Translate Document'}
            </button>
          </div>
        ) : (
          <div className="progress-section">
            <TranslationProgress 
              jobId={jobId} 
              onComplete={handleReset}
            />
          </div>
        )}
      </main>

      <footer className="App-footer">
        <p>Powered by Ollama & Local LLM • Built with ❤️</p>
      </footer>
    </div>
  );
}

export default App;

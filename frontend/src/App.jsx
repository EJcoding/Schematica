// npm run dev

import { Copy, Database, Loader2, Sparkles } from 'lucide-react';
import { useState } from 'react';

const App = () => {
  const [prompt, setPrompt] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [copied, setCopied] = useState(false);

  const handleGenerate = async () => {
    if (!prompt.trim()) return;
    
    setLoading(true);
    try {
      const response = await fetch('http://localhost:8000/mvp_generate', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ description: prompt }),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();
      setResult(data);
    } catch (error) {
      console.error('Error generating schema:', error);
      // You could add error state handling here
      setResult({
        design: "Error generating design. Please try again.",
        sql: "-- Error occurred while generating SQL"
      });
    } finally {
      setLoading(false);
    }
  };

  const handleClear = () => {
    setPrompt('');
    setResult(null);
    setCopied(false);
  };

  const copyToClipboard = async () => {
    try {
      await navigator.clipboard.writeText(result.sql);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy text: ', err);
    }
  };

  return (
    <div className="min-h-screen bg-black text-white">
      <div className="container mx-auto px-4 py-12 max-w-4xl">
        
        {/* Header Section */}
        <div className="text-center mb-12">
          <div className="flex items-center justify-center gap-3 mb-4">
            <Database className="w-10 h-10 text-cyan-400" />
            <h1 className="text-5xl font-bold bg-gradient-to-r from-cyan-400 via-blue-500 to-purple-600 bg-clip-text text-transparent">
              Schematica
            </h1>
          </div>
          <p className="text-gray-300 text-lg mx-auto leading-relaxed">
            Your AI architect that designs the blueprint for your database schema in seconds
          </p>
        </div>

        {/* Input Section */}
        <div className="bg-gray-900 rounded-xl border border-gray-800 p-6 mb-8 shadow-2xl">
          <div className="mb-4">
            <label htmlFor="prompt" className="block text-sm font-medium text-gray-300 mb-2">
              Describe your application idea
            </label>
            <textarea
              id="prompt"
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="e.g., Create a database for an e-commerce website..."
              className="w-full h-32 px-4 py-3 bg-gray-800 border border-gray-700 rounded-lg text-white placeholder-gray-500 focus:ring-2 focus:ring-cyan-500 focus:border-transparent resize-none transition-all duration-200"
            />
          </div>
          
          <div className="flex gap-3">
            <button
              onClick={handleGenerate}
              disabled={!prompt.trim() || loading}
              className="flex items-center gap-2 px-6 py-3 bg-gradient-to-r from-cyan-500 to-blue-600 text-white font-medium rounded-lg hover:from-cyan-600 hover:to-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 shadow-lg hover:shadow-cyan-500/25"
            >
              {loading ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Building...
                </>
              ) : (
                <>
                  <Sparkles className="w-4 h-4" />
                  Generate
                </>
              )}
            </button>
            
            <button
              onClick={handleClear}
              className="px-6 py-3 bg-gray-800 text-gray-300 font-medium rounded-lg hover:bg-gray-700 border border-gray-700 hover:border-gray-600 transition-all duration-200"
            >
              Clear
            </button>
          </div>
        </div>

        {/* Results Section */}
        {result && (
          <div className="space-y-8">
            
            {/* Blueprint Section */}
            <div className="bg-gray-900 rounded-xl border border-gray-800 overflow-hidden shadow-2xl">
              <div className="bg-gradient-to-r from-purple-600 to-pink-600 px-6 py-4">
                <h2 className="text-xl font-semibold text-white flex items-center gap-2">
                  <Database className="w-5 h-5" />
                  Blueprint
                </h2>
              </div>
              <div className="p-6">
                <div className="prose prose-invert max-w-none">
                  <pre className="whitespace-pre-wrap text-gray-300 text-sm leading-relaxed font-mono bg-gray-800 p-4 rounded-lg border border-gray-700 overflow-x-auto">
                    {result.design}
                  </pre>
                </div>
              </div>
            </div>

            {/* SQL Section */}
            <div className="bg-gray-900 rounded-xl border border-gray-800 overflow-hidden shadow-2xl">
              <div className="bg-gradient-to-r from-green-600 to-teal-600 px-6 py-4 flex items-center justify-between">
                <h2 className="text-xl font-semibold text-white flex items-center gap-2">
                  <Database className="w-5 h-5" />
                  SQL
                </h2>
                <button
                  onClick={copyToClipboard}
                  className="flex items-center gap-2 px-4 py-2 bg-black bg-opacity-30 hover:bg-opacity-50 text-white text-sm font-medium rounded-lg transition-all duration-200 border border-white border-opacity-20"
                >
                  <Copy className="w-4 h-4 text-white" />
                  {copied ? 'Copied!' : 'Copy'}
                </button>
              </div>
              <div className="p-6">
                <pre className="text-green-400 text-sm font-mono bg-gray-800 p-4 rounded-lg border border-gray-700 overflow-x-auto leading-relaxed">
                  {result.sql}
                </pre>
              </div>
            </div>
            
          </div>
        )}
        
      </div>
    </div>
  );
};

export default App;
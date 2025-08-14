import React, { useState } from 'react';
import { useKeycloak } from '@react-keycloak/web';

const ReportPage: React.FC = () => {
  const { keycloak, initialized } = useKeycloak();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

 const downloadReport = async () => {
  if (!keycloak?.token) {
    setError('Требуется авторизация');
    return;
  }

  try {
    setLoading(true);
    setError(null);

    await keycloak.updateToken(30);

    const response = await fetch(`${process.env.REACT_APP_API_URL}/reports`, {
      headers: {
        'Authorization': `Bearer ${keycloak.token}`
      }
    });

    if (!response.ok) {
      throw new Error(`Ошибка HTTP: ${response.status}`);
    }

    const reports = await response.json();

    const dataStr = JSON.stringify(reports, null, 2);
    const dataBlob = new Blob([dataStr], { type: 'application/json' });

    const url = window.URL.createObjectURL(dataBlob);
    const link = document.createElement('a');

    const username = keycloak.tokenParsed?.preferred_username || 'reports';
    const dateStr = new Date().toISOString().split('T')[0];
    const filename = `${username}_reports_${dateStr}.json`;

    link.href = url;
    link.setAttribute('download', filename);
    document.body.appendChild(link);

    link.click();

    window.URL.revokeObjectURL(url);
    document.body.removeChild(link);

  } catch (err) {
    setError(err instanceof Error ? err.message : 'Произошла ошибка');
    console.error('Ошибка в downloadReport:', err);
  } finally {
    setLoading(false);
  }
};

  if (!initialized) {
    return <div>Loading...</div>;
  }

  if (!keycloak.authenticated) {
    return (
      <div className="flex flex-col items-center justify-center min-h-screen bg-gray-100">
        <button
          onClick={() => keycloak.login()}
          className="px-4 py-2 bg-blue-500 text-white rounded hover:bg-blue-600"
        >
          Login
        </button>
      </div>
    );
  }

  return (
    <div className="flex flex-col items-center justify-center min-h-screen bg-gray-100">
      <div className="p-8 bg-white rounded-lg shadow-md">
        <h1 className="text-2xl font-bold mb-6">Usage Reports</h1>
        
        <button
          onClick={downloadReport}
          disabled={loading}
          className={`px-4 py-2 bg-blue-500 text-white rounded hover:bg-blue-600 ${
            loading ? 'opacity-50 cursor-not-allowed' : ''
          }`}
        >
          {loading ? 'Generating Report...' : 'Download Report'}
        </button>

        {error && (
          <div className="mt-4 p-4 bg-red-100 text-red-700 rounded">
            {error}
          </div>
        )}
      </div>
    </div>
  );
};

export default ReportPage;
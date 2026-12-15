import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';

// 确保 index.html 里有一个 id="root" 的 div
const rootElement = document.getElementById('root');
if (!rootElement) {
  throw new Error("找不到 root 节点，请检查 index.html");
}

const root = ReactDOM.createRoot(rootElement);
root.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
// src/App.js
import React from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import LandingPage from './pages/LandingPage';
import AuthPage from './pages/AuthPage';
import Dashboard from './pages/Dashboard';
import SensorsPage from './pages/SensorsPage';
import ProfilePage from './pages/ProfilePage';
import 'bootstrap/dist/css/bootstrap.min.css';


function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Landing page (project description) */}
        <Route path="/" element={<LandingPage />} />

        {/* Auth page (login/registration) */}
        <Route path="/auth" element={<AuthPage />} />

        {/* Main app pages (protected) */}
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/sensors" element={<SensorsPage />} />
        <Route path="/profile" element={<ProfilePage />} />

        {/* 404 Fallback */}
        <Route path="*" element={<h2>404 - Page not found</h2>} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;

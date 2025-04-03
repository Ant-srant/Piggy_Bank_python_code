// src/pages/LandingPage.js
import React from 'react';
import { useNavigate } from 'react-router-dom';

function LandingPage() {
  const navigate = useNavigate();

  return (
    <div className="container vh-100 d-flex flex-column justify-content-center align-items-center">
      <h1 className="mb-4">Welcome to Our Awesome Project</h1>
      <p className="text-center" style={{ maxWidth: '600px' }}>
        Lorem ipsum dolor sit amet, consectetur adipiscing elit. 
        Curabitur a nulla sapien. Vivamus at est mauris. Fusce ultrices dictum 
        nibh, quis dapibus neque interdum in. Pellentesque habitant morbi 
        tristique senectus et netus et malesuada fames ac turpis egestas.
      </p>
      <button 
        className="btn btn-primary mt-4" 
        onClick={() => navigate('/auth')}
      >
        Get Started
      </button>
    </div>
  );
}

export default LandingPage;

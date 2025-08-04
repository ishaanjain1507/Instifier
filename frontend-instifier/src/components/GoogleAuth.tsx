'use client';

import React from 'react';
import { GoogleLogin, GoogleOAuthProvider } from '@react-oauth/google';

interface GoogleAuthProps {
  onSuccess: (credentialResponse: any) => void;
  onError?: () => void;
  text?: 'signin_with' | 'signup_with' | 'continue_with' | 'signin';
  disabled?: boolean;
}

const GoogleAuth: React.FC<GoogleAuthProps> = ({ 
  onSuccess, 
  onError, 
  text = 'signin_with',
  disabled = false 
}) => {
  const GOOGLE_CLIENT_ID = process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID;

  if (!GOOGLE_CLIENT_ID) {
    console.error('Google Client ID not found in environment variables');
    return (
      <div className="p-4 bg-red-50 border border-red-200 rounded-lg">
        <p className="text-red-600 text-sm">
          Google authentication is not configured. Please add NEXT_PUBLIC_GOOGLE_CLIENT_ID to your environment variables.
        </p>
      </div>
    );
  }

  return (
    <GoogleOAuthProvider clientId={GOOGLE_CLIENT_ID}>
      <div className={disabled ? 'opacity-50 pointer-events-none' : ''}>
        <GoogleLogin
          onSuccess={onSuccess}
          onError={onError}
          text={text}
          shape="rectangular"
          theme="outline"
          size="large"
          width="100%"
        />
      </div>
    </GoogleOAuthProvider>
  );
};

export default GoogleAuth;

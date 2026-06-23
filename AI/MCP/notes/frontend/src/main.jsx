import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'

import { StytchProvider } from '@stytch/react';
import { createStytchUIClient } from '@stytch/react';

import './index.css'
import App from './App.jsx'

const stytch = createStytchUIClient('public-token-test-9d6b531b-88c6-49c7-ac3a-3e1939a01b35');


createRoot(document.getElementById('root')).render(
  <StrictMode>
    <StytchProvider stytch={stytch}>
      <App />
    </StytchProvider>
  </StrictMode>,
)
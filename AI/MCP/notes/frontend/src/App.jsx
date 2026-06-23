import './App.css'
import { StytchLogin, IdentityProvider, useStytchUser, useStytch } from "@stytch/react";
import { Products } from '@stytch/react';

function App() {
  const { user } = useStytchUser();
  const stytch = useStytch();

  const hasOAuthParams = new URLSearchParams(window.location.search).has("client_id");

  const config = {
    products: [
      Products.passwords,
    ],
    passwordsOptions: {
      loginRedirectURL: "http://localhost:5173/authenticate",
      signupRedirectURL: "http://localhost:5173/authenticate",
      resetPasswordRedirectURL: "http://localhost:5173/reset-password",
    },
    // Add other options as needed
  };
  if (!user) return <StytchLogin config={config} />;

  return (
    <div>
      <button onClick={() => stytch.session.revoke()}>Log out</button>
      {hasOAuthParams ? (
        <IdentityProvider />
      ) : (
        <p>You're logged in. Waiting for an authorization request from Gemini CLI…</p>
      )}
    </div>
  );
}

export default App
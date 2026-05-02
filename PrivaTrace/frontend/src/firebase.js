import { initializeApp } from "firebase/app";
import { getAuth } from "firebase/auth";

const firebaseConfig = {
  apiKey: "AIzaSyDMl86HppKf5ikQr6qJDVJvK7NaLrOGpJw",
  authDomain: "privatrace.firebaseapp.com",
  projectId: "privatrace",
  storageBucket: "privatrace.firebasestorage.app",
  messagingSenderId: "1089417594215",
  appId: "1:1089417594215:web:28a0e5a2e1a4706257dbc2"
};

// Initialize Firebase
const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);
export default app;

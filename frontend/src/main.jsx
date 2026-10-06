import { createRoot } from 'react-dom/client'
import './index.css'
import Register from './register.jsx'
import Login from "./login.jsx";

createRoot(document.getElementById('root')).render(
    <Register />
)
createRoot(document.getElementById('root')).render(
    <Login />
)
import {useState} from "react";


export default function Login() {

    const[formData,setFormData] = useState({
        email:"",
        password:""})

    const [loading, setLoading] = useState(false);
    const [message, setMessage] = useState(null);
    const [error, setError] = useState(null);

    const API_URL = import.meta.env.VITE_API_URL.replace(/\/$/, '');
    const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };




}
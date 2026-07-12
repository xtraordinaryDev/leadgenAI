import { Link } from "react-router-dom";

export default function Logo({ to = "/" }) {
  return (
    <Link to={to} className="logo">
      <img src="/logo.png" alt="X-traordinary LeadGen" className="logo-img" />
      <span className="logo-text">
        X-traordinary&nbsp;<span className="logo-accent">LeadGen</span>
      </span>
    </Link>
  );
}

import { Link } from "react-router-dom";

export default function Logo({ to = "/" }) {
  return (
    <Link to={to} className="logo">
      <span className="logo-mark">🎯</span>
      LeadGen&nbsp;AI
    </Link>
  );
}

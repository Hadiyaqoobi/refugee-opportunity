import { Link, useLocation } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { Globe } from "lucide-react";

const Header = () => {
  const location = useLocation();
  
  const isActive = (path: string) => location.pathname === path;
  
  return (
    <header className="sticky top-0 z-50 w-full border-b border-border bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/80">
      <div className="container mx-auto flex h-16 items-center justify-between px-4">
        <Link to="/" className="flex items-center space-x-2">
          <Globe className="h-6 w-6 text-primary" />
          <span className="text-xl font-bold text-foreground">RefugeeOps</span>
        </Link>
        
        <nav className="hidden md:flex items-center space-x-6">
          <Link 
            to="/" 
            className={`text-sm font-medium transition-colors hover:text-primary ${
              isActive("/") ? "text-primary" : "text-foreground/80"
            }`}
          >
            Home
          </Link>
          <Link 
            to="/opportunities" 
            className={`text-sm font-medium transition-colors hover:text-primary ${
              isActive("/opportunities") ? "text-primary" : "text-foreground/80"
            }`}
          >
            Opportunities
          </Link>
          <Link to="/register">
            <Button variant={isActive("/register") ? "default" : "outline"} size="sm">
              Register
            </Button>
          </Link>
        </nav>
        
        <div className="md:hidden">
          <Link to="/register">
            <Button size="sm">Register</Button>
          </Link>
        </div>
      </div>
    </header>
  );
};

export default Header;

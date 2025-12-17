import { Globe, Mail, Heart } from "lucide-react";

const Footer = () => {
  return (
    <footer className="border-t border-border bg-muted/30">
      <div className="container mx-auto px-4 py-8">
        <div className="flex flex-col items-center justify-between gap-4 md:flex-row">
          <div className="flex items-center space-x-2">
            <Globe className="h-5 w-5 text-primary" />
            <span className="text-sm font-semibold text-foreground">RefugeeOps</span>
          </div>
          
          <div className="flex items-center space-x-4 text-sm text-muted-foreground">
            <a href="mailto:info@refugeeops.org" className="flex items-center gap-1 hover:text-primary transition-colors">
              <Mail className="h-4 w-4" />
              <span className="hidden sm:inline">Contact Us</span>
            </a>
            <span>•</span>
            <span className="flex items-center gap-1">
              Made with <Heart className="h-4 w-4 fill-destructive text-destructive" /> for refugees worldwide
            </span>
          </div>
          
          <p className="text-sm text-muted-foreground">
            © 2025 Refugee Opportunities Project
          </p>
        </div>
      </div>
    </footer>
  );
};

export default Footer;

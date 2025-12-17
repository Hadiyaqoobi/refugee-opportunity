import { Link } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import Header from "@/components/Header";
import Footer from "@/components/Footer";
import { Search, Mail, Globe, Briefcase, GraduationCap, BookOpen } from "lucide-react";

const Index = () => {
  const features = [
    {
      icon: Search,
      title: "Automated Scanning",
      description: "We continuously scan trusted humanitarian websites for the latest opportunities.",
    },
    {
      icon: Mail,
      title: "Personalized Emails",
      description: "Receive opportunities tailored to your preferences, delivered straight to your inbox.",
    },
    {
      icon: Globe,
      title: "Global NGO Sources",
      description: "Access opportunities from UNHCR, IOM, IRC, and other trusted organizations worldwide.",
    },
  ];

  const opportunityTypes = [
    { icon: Briefcase, label: "Jobs" },
    { icon: GraduationCap, label: "Scholarships" },
    { icon: BookOpen, label: "Training" },
  ];

  return (
    <div className="min-h-screen flex flex-col bg-background">
      <Header />
      
      <main className="flex-1">
        {/* Hero Section */}
        <section className="relative overflow-hidden bg-gradient-to-br from-hero-gradient-from to-hero-gradient-to py-20 md:py-32">
          <div className="container mx-auto px-4">
            <div className="mx-auto max-w-3xl text-center text-white">
              <h1 className="mb-6 text-4xl font-bold tracking-tight sm:text-5xl md:text-6xl">
                Find Refugee-Friendly Jobs, Scholarships & Training
              </h1>
              <p className="mb-8 text-lg md:text-xl text-white/90">
                We scan trusted humanitarian websites and send personalized opportunities — delivered to your email.
              </p>
              <div className="flex flex-col sm:flex-row gap-4 justify-center">
                <Link to="/register">
                  <Button size="lg" variant="secondary" className="w-full sm:w-auto text-base font-semibold">
                    Register Now
                  </Button>
                </Link>
                <Link to="/opportunities">
                  <Button size="lg" variant="outline" className="w-full sm:w-auto text-base font-semibold bg-white/10 border-white/30 text-white hover:bg-white/20 hover:text-white">
                    Browse Opportunities
                  </Button>
                </Link>
              </div>
            </div>
          </div>
        </section>

        {/* Features Section */}
        <section className="py-16 md:py-24">
          <div className="container mx-auto px-4">
            <h2 className="mb-12 text-center text-3xl font-bold text-foreground">
              How It Works
            </h2>
            <div className="grid gap-8 md:grid-cols-3">
              {features.map((feature) => (
                <Card key={feature.title} className="text-center shadow-card border-border/50">
                  <CardContent className="pt-8 pb-8">
                    <div className="mb-4 inline-flex h-16 w-16 items-center justify-center rounded-full bg-feature-bg">
                      <feature.icon className="h-8 w-8 text-primary" />
                    </div>
                    <h3 className="mb-3 text-xl font-semibold text-foreground">
                      {feature.title}
                    </h3>
                    <p className="text-muted-foreground leading-relaxed">
                      {feature.description}
                    </p>
                  </CardContent>
                </Card>
              ))}
            </div>
          </div>
        </section>

        {/* Opportunity Types Section */}
        <section className="py-16 md:py-24 bg-muted/30">
          <div className="container mx-auto px-4">
            <h2 className="mb-8 text-center text-3xl font-bold text-foreground">
              What We Offer
            </h2>
            <div className="flex flex-wrap justify-center gap-6">
              {opportunityTypes.map((type) => (
                <div
                  key={type.label}
                  className="flex items-center gap-3 rounded-lg bg-card px-6 py-4 shadow-card"
                >
                  <type.icon className="h-6 w-6 text-primary" />
                  <span className="font-medium text-foreground">{type.label}</span>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* CTA Section */}
        <section className="py-16 md:py-24">
          <div className="container mx-auto px-4">
            <div className="mx-auto max-w-2xl text-center">
              <h2 className="mb-4 text-3xl font-bold text-foreground">
                Ready to Get Started?
              </h2>
              <p className="mb-8 text-lg text-muted-foreground">
                Join thousands of refugees finding opportunities through our platform.
              </p>
              <Link to="/register">
                <Button size="lg" className="text-base font-semibold">
                  Create Your Free Account
                </Button>
              </Link>
            </div>
          </div>
        </section>
      </main>

      <Footer />
    </div>
  );
};

export default Index;

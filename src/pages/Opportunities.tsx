import { useState } from "react";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Card, CardContent } from "@/components/ui/card";
import Header from "@/components/Header";
import Footer from "@/components/Footer";
import OpportunityCard from "@/components/OpportunityCard";
import { Search } from "lucide-react";

// Sample data - in production, this would come from your Flask backend
const sampleOpportunities = [
  {
    id: 1,
    title: "Software Developer Position - Remote",
    source: "UNHCR Careers",
    url: "https://www.unhcr.org/careers",
    category: "Jobs",
  },
  {
    id: 2,
    title: "Full Scholarship for Graduate Studies",
    source: "IOM Education Programs",
    url: "https://www.iom.int/education",
    category: "Scholarships",
  },
  {
    id: 3,
    title: "Professional Development Training Course",
    source: "IRC Skills Training",
    url: "https://www.rescue.org/training",
    category: "Training",
  },
  {
    id: 4,
    title: "Data Analyst Internship Program",
    source: "UNHCR Careers",
    url: "https://www.unhcr.org/careers",
    category: "Internships",
  },
  {
    id: 5,
    title: "English Language Mentorship Program",
    source: "RefugePoint",
    url: "https://www.refugepoint.org",
    category: "Mentorship",
  },
  {
    id: 6,
    title: "Web Development Online Course - Free",
    source: "Coursera for Refugees",
    url: "https://www.coursera.org/refugees",
    category: "Courses",
  },
];

const Opportunities = () => {
  const [searchTerm, setSearchTerm] = useState("");
  const [sourceFilter, setSourceFilter] = useState("all");

  // Get unique sources for the filter
  const sources = ["all", ...Array.from(new Set(sampleOpportunities.map((opp) => opp.source)))];

  // Filter opportunities based on search and source
  const filteredOpportunities = sampleOpportunities.filter((opp) => {
    const matchesSearch = opp.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         opp.source.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesSource = sourceFilter === "all" || opp.source === sourceFilter;
    return matchesSearch && matchesSource;
  });

  // Group opportunities by source
  const groupedOpportunities = filteredOpportunities.reduce((acc, opp) => {
    if (!acc[opp.source]) {
      acc[opp.source] = [];
    }
    acc[opp.source].push(opp);
    return acc;
  }, {} as Record<string, typeof sampleOpportunities>);

  return (
    <div className="min-h-screen flex flex-col bg-background">
      <Header />
      
      <main className="flex-1 py-12">
        <div className="container mx-auto px-4">
          <div className="mb-8 text-center">
            <h1 className="text-4xl font-bold text-foreground mb-2">
              Latest Opportunities
            </h1>
            <p className="text-muted-foreground text-lg">
              Explore current opportunities from trusted humanitarian organizations
            </p>
          </div>

          {/* Filter Section */}
          <Card className="mb-8 shadow-card">
            <CardContent className="pt-6">
              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="search">Search</Label>
                  <div className="relative">
                    <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                    <Input
                      id="search"
                      placeholder="Search by keyword..."
                      value={searchTerm}
                      onChange={(e) => setSearchTerm(e.target.value)}
                      className="pl-10"
                    />
                  </div>
                </div>
                
                <div className="space-y-2">
                  <Label htmlFor="source">Filter by Source</Label>
                  <Select value={sourceFilter} onValueChange={setSourceFilter}>
                    <SelectTrigger id="source">
                      <SelectValue placeholder="All sources" />
                    </SelectTrigger>
                    <SelectContent>
                      {sources.map((source) => (
                        <SelectItem key={source} value={source}>
                          {source === "all" ? "All Sources" : source}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Results */}
          {filteredOpportunities.length === 0 ? (
            <Card className="text-center py-12 shadow-card">
              <CardContent>
                <p className="text-muted-foreground text-lg">
                  No opportunities found matching your criteria.
                </p>
              </CardContent>
            </Card>
          ) : (
            <div className="space-y-8">
              {Object.entries(groupedOpportunities).map(([source, opportunities]) => (
                <div key={source}>
                  <h2 className="text-2xl font-semibold text-foreground mb-4 flex items-center gap-2">
                    <span className="h-1 w-8 bg-primary rounded"></span>
                    {source}
                  </h2>
                  <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
                    {opportunities.map((opp) => (
                      <OpportunityCard
                        key={opp.id}
                        title={opp.title}
                        source={opp.source}
                        url={opp.url}
                        category={opp.category}
                      />
                    ))}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </main>

      <Footer />
    </div>
  );
};

export default Opportunities;

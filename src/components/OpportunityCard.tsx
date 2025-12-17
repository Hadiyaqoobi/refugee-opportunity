import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ExternalLink } from "lucide-react";

interface OpportunityCardProps {
  title: string;
  source: string;
  url: string;
  category?: string;
}

const OpportunityCard = ({ title, source, url, category }: OpportunityCardProps) => {
  return (
    <Card className="h-full flex flex-col shadow-card hover:shadow-soft transition-shadow duration-300">
      <CardHeader>
        <div className="flex items-start justify-between gap-2 mb-2">
          <CardTitle className="text-lg leading-tight">{title}</CardTitle>
          {category && (
            <Badge variant="secondary" className="shrink-0 text-xs">
              {category}
            </Badge>
          )}
        </div>
        <CardDescription className="text-sm">{source}</CardDescription>
      </CardHeader>
      <CardFooter className="mt-auto pt-0">
        <Button asChild className="w-full" variant="outline">
          <a href={url} target="_blank" rel="noopener noreferrer" className="flex items-center gap-2">
            View Opportunity
            <ExternalLink className="h-4 w-4" />
          </a>
        </Button>
      </CardFooter>
    </Card>
  );
};

export default OpportunityCard;

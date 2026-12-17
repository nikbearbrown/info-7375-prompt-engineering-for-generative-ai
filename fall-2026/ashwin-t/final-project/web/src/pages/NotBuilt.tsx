import { Link } from "react-router";
import { PageHeader } from "../components/Shell";
import { Empty } from "../components/ui";
import { Hammer } from "lucide-react";

export function NotBuilt({ title, detail }: { title: string; detail: string }) {
  return (
    <>
      <PageHeader title={title} />
      <div className="p-6">
        <Empty
          icon={<Hammer className="h-3.5 w-3.5" />}
          title="This screen is not part of Phase 1"
          detail={
            <>
              {detail}{" "}
              <Link to="/runs" className="text-accent hover:underline">
                Go to Investigations
              </Link>
              .
            </>
          }
        />
      </div>
    </>
  );
}

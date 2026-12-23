import { useEffect, useId, useState } from "react";

let mermaidPromise: Promise<typeof import("mermaid").default> | undefined;

const loadMermaid = () => {
  mermaidPromise ??= import("mermaid").then(({ default: mermaid }) => {
    mermaid.initialize({ startOnLoad: false, securityLevel: "strict", theme: "neutral" });
    return mermaid;
  });
  return mermaidPromise;
};

let renderSequence = 0;

interface MermaidBlockProps {
  source: string;
}

const MermaidBlock = ({ source }: MermaidBlockProps) => {
  const reactId = useId();
  const diagramId = `assistant-diagram-${reactId.replace(/[^a-zA-Z0-9_-]/g, "")}`;
  const [svg, setSvg] = useState("");
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let active = true;
    setSvg("");
    setFailed(false);

    if (source.length > 12000) {
      setFailed(true);
      return () => {
        active = false;
      };
    }

    loadMermaid().then((mermaid) => mermaid.render(`${diagramId}-${++renderSequence}`, source)).then(
      ({ svg: rendered }) => {
        if (active) setSvg(rendered);
      },
      () => {
        if (active) setFailed(true);
      },
    );

    return () => {
      active = false;
    };
  }, [diagramId, source]);

  return (
    <figure className="my-5 min-w-0 max-w-full overflow-hidden rounded-xl border border-border bg-card p-3 sm:p-5">
      <div className="overflow-x-auto" role="img" aria-label="Assistant-generated diagram or chart">
        {svg ? (
          <div className="mx-auto w-full min-w-[280px] [&_svg]:mx-auto [&_svg]:h-auto [&_svg]:max-w-full" dangerouslySetInnerHTML={{ __html: svg }} />
        ) : failed ? (
          <div className="text-sm text-muted-foreground">This diagram could not be rendered. Its source is available below.</div>
        ) : (
          <div className="text-sm text-muted-foreground" role="status">Rendering diagram…</div>
        )}
      </div>
      <details className="mt-3 border-t border-border/60 pt-3 text-sm">
        <summary className="cursor-pointer text-muted-foreground hover:text-foreground">View diagram source</summary>
        <pre className="mt-2 overflow-x-auto rounded-lg bg-muted p-3 text-xs leading-5"><code>{source}</code></pre>
      </details>
    </figure>
  );
};

export default MermaidBlock;

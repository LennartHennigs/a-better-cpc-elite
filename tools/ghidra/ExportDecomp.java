// Ghidra headless post-script: write the decompiled C of every function to one text file.
// usage (see scripts/ghidra-arcelite.sh):  -postScript ExportDecomp.java OUTFILE
// Our own code; the analysed program and its output are third party and stay in work/ (never in the repo).
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;
import java.io.PrintWriter;

public class ExportDecomp extends GhidraScript {
    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length < 1) { printerr("usage: ExportDecomp.java OUTFILE"); return; }
        DecompInterface di = new DecompInterface();
        di.openProgram(currentProgram);
        int n = 0, bad = 0;
        try (PrintWriter out = new PrintWriter(args[0], "UTF-8")) {
            FunctionIterator it = currentProgram.getFunctionManager().getFunctions(true);
            while (it.hasNext() && !monitor.isCancelled()) {
                Function f = it.next();
                DecompileResults r = di.decompileFunction(f, 60, monitor);
                out.println("// ---- " + f.getName() + " @ " + f.getEntryPoint());
                if (r.decompileCompleted() && r.getDecompiledFunction() != null) out.println(r.getDecompiledFunction().getC());
                else { out.println("// decompile failed: " + r.getErrorMessage()); bad++; }
                n++;
            }
        }
        println("ExportDecomp: " + n + " functions, " + bad + " failed -> " + args[0]);
    }
}

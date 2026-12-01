// Ghidra headless pre-script: mark every memory block read-only so that ARM literal-pool loads (ldr rX,[pc,#n]) fold into constants and addresses in the decompiler output.
// ArcElite's image is imported raw (BinaryLoader), so its code block is writable by default and the pool words stay variables.
import ghidra.app.script.GhidraScript;
import ghidra.program.model.mem.MemoryBlock;

public class ReadOnlyBlocks extends GhidraScript {
    @Override
    protected void run() throws Exception {
        for (MemoryBlock b : currentProgram.getMemory().getBlocks()) {
            b.setWrite(false);
            b.setExecute(true);
        }
    }
}

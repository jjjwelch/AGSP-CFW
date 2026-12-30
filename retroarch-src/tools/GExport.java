// writes every function's prototype and all datatypes to a GDT archive
import ghidra.app.script.GhidraScript;import ghidra.program.model.listing.*;import ghidra.program.model.data.*;import java.io.*;
public class GExport extends GhidraScript{public void run()throws Exception{File f=new File("/tmp/types.gdt");if(f.exists())f.delete();FileDataTypeManager a=FileDataTypeManager.createFileArchive(f);int t=a.startTransaction("x");PrintWriter w=new PrintWriter("/tmp/protos.txt");
for(Function fn:currentProgram.getFunctionManager().getFunctions(true)){if(fn.isThunk()||fn.isExternal())continue;String n=fn.getName();if(n.startsWith("_Z")||n.contains("glslang"))continue;try{FunctionDefinitionDataType d=new FunctionDefinitionDataType(fn,false);d.setName("fn_"+n);d.setCategoryPath(new CategoryPath("/fn"));a.addDataType(d,DataTypeConflictHandler.KEEP_HANDLER);w.println(fn.getEntryPoint()+" "+n);}catch(Exception e){}}
w.close();a.endTransaction(t,true);a.save();a.close();}}

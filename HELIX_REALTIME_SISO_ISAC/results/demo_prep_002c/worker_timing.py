"""Add passive elapsed-time observations to the two host MATLAB IPC wait helpers."""
from pathlib import Path
from controller import checked,descriptor,load,atomic_bytes,atomic_json


def instrument(root,source,tag):
    config=root/'SOURCE_IDENTITY.json'
    identity=load(config)
    if checked(identity[tag])!=source:raise ValueError('worker source identity')
    text=source.read_text()
    if tag=='wrapper':
        points=[('function await(path,root,timeout)','file', 'path'),
                ('function finished=await_admission(path,root,timeout,ordinal,config_path,last_admission)','admit','path')]
    else:
        points=[('function await_file(path,seconds,worker_deadline,kind,root)','ack','path'),
                ('function [finished,spec]=await_rolling(root,c,config_path,ordinal,last_request,worker_deadline)','request',"sprintf('%d',ordinal)")]
    for declaration,phase,path in points:
        if text.count(declaration)!=1:raise ValueError('MATLAB wait helper changed')
        text=text.replace(declaration,declaration+"\nt0=java.lang.System.nanoTime();\nwatch=onCleanup(@() tdm_wait_log(root,'"+phase+"',"+path+",t0));")
    text += """
function tdm_wait_log(root,tag,path,t0)
t1=java.lang.System.nanoTime();
fid=fopen(fullfile(root,'MATLAB_WAITS.tsv'),'a');
assert(fid>=0,'cannot write MATLAB wait timing');
cleanup=onCleanup(@() fclose(fid));
fprintf(fid,'%s\\t%s\\t%d\\t%d\\n',tag,path,t0,t1);
end
"""
    out=root/'timed_worker'/source.name
    atomic_bytes(out,text.encode())
    identity['original_'+tag]=identity[tag];identity[tag]=descriptor(out)
    atomic_json(config,identity)
    return out

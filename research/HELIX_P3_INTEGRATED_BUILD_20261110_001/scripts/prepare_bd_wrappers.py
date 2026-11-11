from pathlib import Path
import re,json
T=Path(__file__).resolve().parents[1]
for leaf,top,core in [('tx_buffer_top_0','design_1_tx_buffer_top_0_0','tx_buffer_top'),('TxUpsampleIFS_5G_IP_0','design_1_TxUpsampleIFS_5G_IP_0_0','TxUpsampleIFS_top_wrp')]:
 s=(T/'reports'/f'{leaf}_e81.v').read_text();s=s[s.index('module '):s.index('endmodule')];s=re.sub(r'\(\*.*?\*\)','',s,flags=re.S)
 decl=re.findall(r'\b(?:input|output)\s+(?:\[[^\]]+\])?\s*\w+\s*;',s)
 names=[re.search(r'(\w+)\s*;',x).group(1) for x in decl]
 more=['p3_permit','p3_collecting','p3_commit','p3_release','p3_frame_fault','p3_fault_code']
 for name in more:
  direction='input' if ((core=='tx_buffer_top')==(name=='p3_permit')) else 'output'
  decl.append(f'{direction} '+('[2:0] ' if name=='p3_fault_code' else '')+name+';')
 text='// Explicit e81 BD boundary; preserve U0 hierarchy and all original pins.\nmodule '+top+'('+','.join(names+more)+');\n'+'\n'.join(decl)+'\n'
 text+='(* KEEP_HIERARCHY="yes" *) '+core+' U0 (\n'+',\n'.join('.'+n+'('+n+')' for n in names+more)+');\nendmodule\n'
 (T/'src'/f'{top}.v').write_text(text)

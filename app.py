import io, os, json, sqlite3, tempfile
from datetime import datetime
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()
st.set_page_config(page_title='DataDocAI', page_icon='📘', layout='wide')

DB_PATH = 'datadocai_history.db'
UNDOC = 'Undocumented - insufficient metadata.'

class DescriptionResult(BaseModel):
    description: str = Field(description='Evidence-grounded description; use the exact undocumented phrase if evidence is insufficient.')

class VerificationResult(BaseModel):
    status: str
    evidence_match: str
    reason: str


def init_db():
    with sqlite3.connect(DB_PATH) as con:
        con.execute('''CREATE TABLE IF NOT EXISTS reviews (id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT, filename TEXT, rows_count INTEGER, columns_count INTEGER, missing_cells INTEGER, duplicate_rows INTEGER, approved_dictionary TEXT)''')


def load_dataset(file):
    name = file.name.lower()
    if name.endswith('.csv'):
        try: return pd.read_csv(file)
        except UnicodeDecodeError:
            file.seek(0); return pd.read_csv(file, encoding='latin-1')
    if name.endswith(('.xlsx', '.xls')):
        return pd.read_excel(file)
    raise ValueError('Please upload a CSV or Excel file.')


def load_metadata(file):
    if file is None: return {}
    meta = pd.read_csv(file) if file.name.lower().endswith('.csv') else pd.read_excel(file)
    lower = {str(c).strip().lower(): c for c in meta.columns}
    col_key = next((lower[k] for k in ['column', 'column name', 'field', 'field name'] if k in lower), None)
    desc_key = next((lower[k] for k in ['description', 'meaning', 'definition', 'metadata'] if k in lower), None)
    if col_key is None or desc_key is None:
        raise ValueError('Metadata file must contain a column-name field (Column) and a Description field.')
    return {str(r[col_key]).strip(): str(r[desc_key]).strip() for _, r in meta.iterrows() if pd.notna(r[col_key]) and pd.notna(r[desc_key]) and str(r[desc_key]).strip()}


def profile_dataset(df):
    details=[]
    for c in df.columns:
        details.append({'Column Name':str(c),'Data Type':str(df[c].dtype),'Missing Values':int(df[c].isna().sum()),'Unique Values':int(df[c].nunique()),'Sample Values':', '.join(df[c].dropna().astype(str).unique()[:3])})
    return {'rows':len(df),'columns':len(df.columns),'column_details':details,'duplicate_rows':int(df.duplicated().sum()),'statistics':df.describe(include='all').fillna('').to_dict()}


def column_evidence(df, c):
    s=df[c]; vals=s.dropna().astype(str).unique()[:5]
    bits=[f'Column: {c}',f'Data type: {s.dtype}',f'Rows: {len(df)}',f'Missing values: {int(s.isna().sum())}',f'Unique non-null values: {int(s.nunique())}',f'Sample values: {", ".join(vals) if len(vals) else "No non-null samples"}']
    if pd.api.types.is_numeric_dtype(s):
        x=s.dropna()
        if len(x): bits.append(f'Observed min: {x.min()}; max: {x.max()}; mean: {x.mean():.3f}')
    else:
        counts=s.value_counts(dropna=True).head(5)
        if len(counts): bits.append('Most frequent observed values: '+', '.join(f'{k} ({v})' for k,v in counts.items()))
    return '\n'.join(bits)


def retrieve_context(query, docs):
    # Semantic retrieval via sentence-transformers + Chroma when available; safe lexical fallback.
    try:
        from langchain_huggingface import HuggingFaceEmbeddings
        from langchain_chroma import Chroma
        embeddings=HuggingFaceEmbeddings(model_name='sentence-transformers/all-MiniLM-L6-v2')
        with tempfile.TemporaryDirectory() as folder:
            store=Chroma.from_texts(texts=list(docs.values()), metadatas=[{'column':k} for k in docs], embedding=embeddings, persist_directory=folder)
            found=store.similarity_search(query, k=1)
            return found[0].page_content if found else ''
    except Exception:
        q=set(str(query).lower().replace('_',' ').split())
        best=''; score=-1
        for doc in docs.values():
            words=set(doc.lower().replace('_',' ').split()); cur=len(q & words)
            if cur>score: best,score=doc,cur
        return best


def get_llm():
    key=os.getenv('GROQ_API_KEY','').strip()
    if not key: return None
    try:
        from langchain_groq import ChatGroq
        return ChatGroq(model=os.getenv('GROQ_MODEL','openai/gpt-oss-20b'), temperature=0, api_key=key)
    except Exception as e:
        st.warning(f'Groq could not be initialized: {e}')
        return None


def generate_description(llm, col, evidence, metadata):
    if metadata:
        return metadata, 'Provided metadata'
    if llm is None: return UNDOC, 'Human review required — no metadata supplied and no LLM key configured'
    prompt=f'''You are a conservative dataset documentation assistant. Describe the column only using explicit user-provided metadata or evidence. Do not infer business meaning from the column name, sample values, or data type. Observed values can describe format/type only, not what the field means. If metadata does not explicitly explain meaning, return exactly: {UNDOC}\n\nColumn: {col}\nDataset evidence:\n{evidence}\n\nReturn only the description.'''
    try:
        result=llm.invoke(prompt).content.strip()
        if not result or 'undocumented' in result.lower(): return UNDOC, 'Human review required'
        return result, 'AI draft — verify before approval'
    except Exception as e: return UNDOC, f'LLM error; human review required: {e}'


def verify_description(llm, col, desc, evidence, metadata):
    if not metadata or not desc or UNDOC.lower() in desc.lower():
        return {'Verification Status':'Needs Human Review','Evidence Match':'0%','Reason':'No explicit metadata definition is available.'}
    if llm is None:
        return {'Verification Status':'Needs Human Review','Evidence Match':'Not assessed','Reason':'Groq API key is not configured. Metadata is displayed as supplied, not independently verified.'}
    prompt=f'''Review whether the description is supported by the supplied metadata. Do not treat column names or sample values as proof of business meaning. Return JSON with status (Consistent with Dataset Evidence, Partially Supported, or Needs Human Review), evidence_match (percentage string), and reason. If the metadata explicitly states the definition, it may be consistent.\nColumn: {col}\nDescription: {desc}\nMetadata/evidence: {evidence}'''
    try:
        raw=llm.invoke(prompt).content.strip().replace('```json','').replace('```','').strip()
        data=json.loads(raw)
        status=data.get('status','Needs Human Review')
        if status not in ['Consistent with Dataset Evidence','Partially Supported','Needs Human Review']: status='Needs Human Review'
        return {'Verification Status':status,'Evidence Match':str(data.get('evidence_match','Not stated')),'Reason':str(data.get('reason','Review manually.'))}
    except Exception:
        return {'Verification Status':'Needs Human Review','Evidence Match':'Not assessed','Reason':'Could not parse verification response; review manually.'}


def quality_report(df):
    rows,cols=df.shape; total=rows*cols; missing=int(df.isna().sum().sum()); duplicates=int(df.duplicated().sum()); report=[]; recommendations=[]
    for c in df.columns:
        s=df[c]; miss=int(s.isna().sum()); out=0; issues=[]
        if miss: issues.append(f'{miss} missing values')
        if rows>1 and s.nunique(dropna=False)<=1: issues.append('All values are repeated')
        if pd.api.types.is_numeric_dtype(s):
            x=s.dropna()
            if len(x)>=4:
                q1=x.quantile(.25); q3=x.quantile(.75); iqr=q3-q1
                if iqr>0: out=int(((x<q1-1.5*iqr)|(x>q3+1.5*iqr)).sum())
                if out: issues.append(f'{out} potential outliers')
        report.append({'Column':c,'Data Type':str(s.dtype),'Missing Values':miss,'Missing (%)':round(miss/rows*100,2) if rows else 0,'Unique Values':int(s.nunique()),'Potential Outliers':out,'Status':'Needs Review' if issues else 'Good','Issues':'; '.join(issues) if issues else 'No issues detected'})
    if missing: recommendations.append('Review missing values and decide whether to fill or retain them.')
    if duplicates: recommendations.append(f'Review the {duplicates} duplicate rows before deciding whether to remove them.')
    if any(x['Potential Outliers'] for x in report): recommendations.append('Investigate potential numeric outliers before modifying the data.')
    if not recommendations: recommendations.append('No issues detected by the current quality checks.')
    return {'summary':{'Total Rows':rows,'Total Columns':cols,'Missing Cells':missing,'Missing Percentage':round(missing/total*100,2) if total else 0,'Duplicate Rows':duplicates,'Columns Needing Review':sum(x['Status']=='Needs Review' for x in report)},'column_report':pd.DataFrame(report),'recommendations':recommendations}


def make_pdf(filename, summary, qdf, dictionary):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet
    buf=io.BytesIO(); doc=SimpleDocTemplate(buf,pagesize=A4); styles=getSampleStyleSheet(); story=[Paragraph('DataDocAI — Dataset Quality Report',styles['Title']),Paragraph(f'Dataset: {filename}',styles['Normal']),Paragraph(f'Generated: {datetime.now().strftime("%d %b %Y, %H:%M")}',styles['Normal']),Spacer(1,14)]
    story.append(Paragraph('Overall Summary',styles['Heading2']))
    data=[['Metric','Value']]+[[k,str(v)] for k,v in summary.items()]
    t=Table(data,repeatRows=1); t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#263B50')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.4,colors.grey),('PADDING',(0,0),(-1,-1),6)])); story += [t,Spacer(1,14),Paragraph('Column Quality Review',styles['Heading2'])]
    qdata=[list(qdf.columns)]+qdf.astype(str).values.tolist(); qt=Table(qdata,repeatRows=1); qt.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#438F8A')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.3,colors.grey),('FONTSIZE',(0,0),(-1,-1),7),('VALIGN',(0,0),(-1,-1),'TOP')])); story += [qt,Spacer(1,14),Paragraph('Reviewed Data Dictionary',styles['Heading2'])]
    ddata=[['Column','Data type','Description','Review status']]+[[str(x['Column']),str(x['Data Type']),str(x['Description']),str(x['Verification Status'])] for x in dictionary]; dt=Table(ddata,repeatRows=1,colWidths=[75,55,260,90]); dt.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#263B50')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.3,colors.grey),('FONTSIZE',(0,0),(-1,-1),7),('VALIGN',(0,0),(-1,-1),'TOP')])); story.append(dt); doc.build(story); return buf.getvalue()

init_db()
st.title('📘 DataDocAI')
st.caption('Agentic dataset documentation review • Evidence-based descriptions • Human approval')
with st.sidebar:
    st.header('Project settings')
    st.write('**LLM provider:** Groq (optional)')
    st.write('Add `GROQ_API_KEY` in Streamlit Secrets to enable AI drafting and verification.')
    st.info('The app never treats sample values or column names as proof of business meaning. Missing definitions are flagged for human review.')

up=st.file_uploader('Upload your dataset',type=['csv','xlsx','xls'])
meta_file=st.file_uploader('Upload metadata (optional)',type=['csv','xlsx'],help='Include columns named Column and Description. Each description should be an approved definition.')
if up:
    try:
        df=load_dataset(up)
        if df.empty: st.error('The uploaded dataset is empty.'); st.stop()
        if len(df.columns)==0: st.error('No columns were found.'); st.stop()
        metadata=load_metadata(meta_file)
        st.success(f'Loaded {up.name} successfully.')
        st.subheader('Dataset preview'); st.dataframe(df.head(20),use_container_width=True)
        prof=profile_dataset(df); quality=quality_report(df)
        a,b,c,d=st.columns(4)
        a.metric('Rows',f"{prof['rows']:,}"); b.metric('Columns',prof['columns']); c.metric('Missing cells',quality['summary']['Missing Cells']); d.metric('Duplicate rows',quality['summary']['Duplicate Rows'])
        tabs=st.tabs(['Overview & Profiling','Data Dictionary','Quality Review','Downloads & History'])
        with tabs[0]:
            st.subheader('Column profile'); st.dataframe(pd.DataFrame(prof['column_details']),use_container_width=True)
            missing_df=pd.DataFrame({'Column':df.columns,'Missing values':[int(df[x].isna().sum()) for x in df.columns]})
            st.plotly_chart(px.bar(missing_df,x='Column',y='Missing values',title='Missing values by column'),use_container_width=True)
            st.write('Descriptive statistics'); st.dataframe(df.describe(include='all').T.fillna(''),use_container_width=True)
        with tabs[1]:
            st.write('Add or edit definitions below. Definitions supplied by the metadata file are prefilled. Undocumented fields remain flagged.')
            llm=get_llm(); docs={str(col):column_evidence(df,col) for col in df.columns}
            if st.button('Generate / review data dictionary',type='primary'):
                entries=[]
                for col in df.columns:
                    desc,source=generate_description(llm,str(col),docs[str(col)],metadata.get(str(col),''))
                    ev=metadata.get(str(col),'') or docs[str(col)]
                    ver=verify_description(llm,str(col),desc,ev,bool(metadata.get(str(col),'')))
                    entries.append({'Column':str(col),'Data Type':str(df[col].dtype),'Description':desc,'Source':source,'Missing Values':int(df[col].isna().sum()),'Unique Values':int(df[col].nunique()),'Sample Values':', '.join(df[col].dropna().astype(str).unique()[:3]),'Verification Status':ver['Verification Status'],'Evidence Match':ver['Evidence Match'],'Reason':ver['Reason']})
                st.session_state['dictionary_'+up.name]=entries
            key='dictionary_'+up.name
            if key in st.session_state:
                entries=st.session_state[key]
                edited=[]
                for i,item in enumerate(entries):
                    with st.expander(f"{item['Column']} — {item['Verification Status']}",expanded=item['Verification Status']=='Needs Human Review'):
                        desc=st.text_area('Description',item['Description'],key=f'desc_{up.name}_{i}')
                        approved=st.checkbox('I have reviewed and approve this description',key=f'appr_{up.name}_{i}')
                        item2={**item,'Description':desc,'Verification Status':'Human Approved' if approved else item['Verification Status'],'Reason':'Approved by user' if approved else item['Reason']}
                        edited.append(item2)
                        st.caption(f"Evidence: {docs[item['Column']]}")
                st.session_state[key]=edited
                st.dataframe(pd.DataFrame(edited),use_container_width=True)
            else: st.info('Click **Generate / review data dictionary** to create the first draft. Upload metadata to enable grounded definitions.')
        with tabs[2]:
            st.subheader('Data quality summary'); st.dataframe(pd.DataFrame([quality['summary']]),use_container_width=True)
            st.dataframe(quality['column_report'],use_container_width=True)
            st.subheader('Recommendations')
            for r in quality['recommendations']: st.write('• '+r)
            st.caption('Potential outliers are flagged for investigation, not automatically treated as errors. The original dataset is not modified.')
        with tabs[3]:
            key='dictionary_'+up.name; entries=st.session_state.get(key,[])
            if entries:
                export_df=pd.DataFrame(entries)
                xbuf=io.BytesIO()
                with pd.ExcelWriter(xbuf,engine='openpyxl') as writer:
                    export_df.to_excel(writer,index=False,sheet_name='Data Dictionary')
                    quality['column_report'].to_excel(writer,index=False,sheet_name='Quality Review')
                    pd.DataFrame([quality['summary']]).to_excel(writer,index=False,sheet_name='Summary')
                st.download_button('⬇️ Download reviewed Excel workbook',xbuf.getvalue(),file_name='DataDocAI_review.xlsx',mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
                pdf=make_pdf(up.name,quality['summary'],quality['column_report'],entries)
                st.download_button('⬇️ Download PDF quality report',pdf,file_name='DataDocAI_quality_report.pdf',mime='application/pdf')
                if st.button('Save review to history'):
                    with sqlite3.connect(DB_PATH) as con:
                        con.execute('INSERT INTO reviews(timestamp,filename,rows_count,columns_count,missing_cells,duplicate_rows,approved_dictionary) VALUES(?,?,?,?,?,?,?)',(datetime.now().isoformat(timespec='seconds'),up.name,len(df),len(df.columns),quality['summary']['Missing Cells'],quality['summary']['Duplicate Rows'],json.dumps(entries)))
                    st.success('Review saved in SQLite history.')
            else: st.info('Generate the data dictionary first to enable reviewed workbook and PDF downloads.')
            st.divider(); st.subheader('Saved review history')
            with sqlite3.connect(DB_PATH) as con: hist=pd.read_sql_query('SELECT id,timestamp,filename,rows_count,columns_count,missing_cells,duplicate_rows FROM reviews ORDER BY id DESC LIMIT 20',con)
            if len(hist): st.dataframe(hist,use_container_width=True)
            else: st.caption('No saved reviews yet.')
    except Exception as e:
        st.error(f'Could not process this upload: {e}')
else:
    st.info('Upload a CSV or Excel dataset to begin.')
    st.markdown('**Workflow:** Data Profiling Agent → Documentation & RAG Agent → Verification Agent → Quality Review Agent → Human approval → Reports')

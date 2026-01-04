from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from models import fs, pdf_collection
from datetime import datetime
from bson import ObjectId
import io

app = FastAPI(title="PDF Upload API", version="1.0")

# Enable CORS for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {
        "message": "PDF Upload API is running",
        "version": "1.0",
        "endpoints": {
            "upload": "/upload-pdf/",
            "list": "/pdfs/",
            "download": "/download-pdf/{file_id}",
            "delete": "/delete-pdf/{file_id}"
        }
    }

@app.post("/upload-pdf/")
async def upload_pdf(file: UploadFile = File(...)):
    """Upload a PDF file to MongoDB GridFS"""
    
    # Validate PDF file
    if not file.filename.endswith('.pdf'):
        raise HTTPException(
            status_code=400, 
            detail="Only PDF files are allowed"
        )
    
    # Check file size (limit to 16MB for demo)
    contents = await file.read()
    file_size = len(contents)
    
    if file_size > 16 * 1024 * 1024:  # 16MB
        raise HTTPException(
            status_code=400,
            detail="File size exceeds 16MB limit"
        )
    
    try:
        # Store PDF in GridFS
        file_id = fs.put(
            contents,
            filename=file.filename,
            content_type="application/pdf",
            upload_date=datetime.utcnow()
        )
        
        # Store metadata in collection
        metadata = {
            "file_id": str(file_id),
            "filename": file.filename,
            "size": file_size,
            "size_mb": round(file_size / (1024 * 1024), 2),
            "upload_date": datetime.utcnow(),
            "content_type": "application/pdf"
        }
        pdf_collection.insert_one(metadata)
        
        return {
            "success": True,
            "message": "PDF uploaded successfully",
            "file_id": str(file_id),
            "filename": file.filename,
            "size_mb": metadata["size_mb"]
        }
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Upload failed: {str(e)}"
        )

@app.get("/pdfs/")
async def get_all_pdfs():
    """Get list of all uploaded PDFs"""
    try:
        pdfs = list(pdf_collection.find({}, {"_id": 0}).sort("upload_date", -1))
        return {
            "success": True,
            "count": len(pdfs),
            "pdfs": pdfs
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch PDFs: {str(e)}"
        )

@app.get("/download-pdf/{file_id}")
async def download_pdf(file_id: str):
    """Download a PDF file by file_id"""
    try:
        pdf_file = fs.get(ObjectId(file_id))
        return StreamingResponse(
            io.BytesIO(pdf_file.read()),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename={pdf_file.filename}"
            }
        )
    except Exception as e:
        raise HTTPException(
            status_code=404,
            detail=f"PDF not found: {str(e)}"
        )

@app.delete("/delete-pdf/{file_id}")
async def delete_pdf(file_id: str):
    """Delete a PDF file from GridFS and metadata"""
    try:
        # Delete from GridFS
        fs.delete(ObjectId(file_id))
        
        # Delete metadata
        result = pdf_collection.delete_one({"file_id": file_id})
        
        if result.deleted_count == 0:
            raise HTTPException(
                status_code=404,
                detail="PDF metadata not found"
            )
        
        return {
            "success": True,
            "message": "PDF deleted successfully",
            "file_id": file_id
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Delete failed: {str(e)}"
        )

@app.get("/health")
async def health_check():
    """Health check endpoint for Railway"""
    return {"status": "healthy"}

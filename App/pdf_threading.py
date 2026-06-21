"""
Multithreaded PDF and Resume Processing operations.
Provides optimized, thread-safe functions for resume analysis operations.
"""

import io
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional, List, Dict, Any
import logging
from threading_utils import get_pool_manager, ParallelExecutor
from pdfminer3.layout import LAParams, LTTextBox
from pdfminer3.pdfpage import PDFPage
from pdfminer3.pdfinterp import PDFResourceManager, PDFPageInterpreter
from pdfminer3.converter import TextConverter
from pyresparser import ResumeParser
import time

logger = logging.getLogger(__name__)


class MultiThreadedPDFReader:
    """
    Thread-safe PDF reader with parallel page processing support.
    """
    
    def __init__(self, num_threads: int = 3):
        """
        Initialize the PDF reader
        
        Args:
            num_threads: Number of threads for parallel processing
        """
        self.num_threads = num_threads
        self.executor = ThreadPoolExecutor(max_workers=num_threads, thread_name_prefix='pdf_')
    
    def read_pdf(self, file_path: str) -> str:
        """
        Read PDF file and extract text (single file, optimized for speed)
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            Extracted text from PDF
        """
        try:
            resource_manager = PDFResourceManager()
            fake_file_handle = io.StringIO()
            converter = TextConverter(resource_manager, fake_file_handle, laparams=LAParams())
            page_interpreter = PDFPageInterpreter(resource_manager, converter)
            
            with open(file_path, 'rb') as fh:
                for page in PDFPage.get_pages(fh, caching=True, check_extractable=True):
                    page_interpreter.process_page(page)
                text = fake_file_handle.getvalue()
            
            converter.close()
            fake_file_handle.close()
            
            logger.info(f"Successfully read PDF: {file_path}")
            return text
        
        except Exception as e:
            logger.error(f"Error reading PDF {file_path}: {str(e)}")
            raise
    
    def read_pdf_async(self, file_path: str):
        """
        Asynchronously read a PDF file using thread pool
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            Future object for the text extraction
        """
        return self.executor.submit(self.read_pdf, file_path)
    
    def read_multiple_pdfs(self, file_paths: List[str]) -> Dict[str, str]:
        """
        Read multiple PDF files in parallel
        
        Args:
            file_paths: List of paths to PDF files
            
        Returns:
            Dictionary mapping file paths to extracted text
        """
        futures = {self.executor.submit(self.read_pdf, path): path for path in file_paths}
        results = {}
        
        for future in as_completed(futures):
            file_path = futures[future]
            try:
                results[file_path] = future.result()
                logger.info(f"Completed reading: {file_path}")
            except Exception as e:
                logger.error(f"Failed to read {file_path}: {str(e)}")
                results[file_path] = None
        
        return results
    
    def shutdown(self):
        """Shutdown the thread pool"""
        self.executor.shutdown(wait=True)


class MultiThreadedResumeParser:
    """
    Thread-safe resume parser with batch processing support.
    """
    
    def __init__(self, num_threads: int = 2):
        """
        Initialize the resume parser
        
        Args:
            num_threads: Number of threads for parallel processing
        """
        self.num_threads = num_threads
        self.executor = ThreadPoolExecutor(max_workers=num_threads, thread_name_prefix='parser_')
    
    def parse_single_resume(self, file_path: str) -> Optional[Dict[str, Any]]:
        """
        Parse a single resume file
        
        Args:
            file_path: Path to the resume file
            
        Returns:
            Dictionary containing extracted resume data
        """
        try:
            parser = ResumeParser(file_path)
            data = parser.get_extracted_data()
            logger.info(f"Successfully parsed resume: {file_path}")
            return data
        
        except Exception as e:
            logger.error(f"Error parsing resume {file_path}: {str(e)}")
            return None
    
    def parse_resume_async(self, file_path: str):
        """
        Asynchronously parse a resume file
        
        Args:
            file_path: Path to the resume file
            
        Returns:
            Future object for the parsing result
        """
        return self.executor.submit(self.parse_single_resume, file_path)
    
    def parse_multiple_resumes(self, file_paths: List[str]) -> Dict[str, Optional[Dict]]:
        """
        Parse multiple resume files in parallel
        
        Args:
            file_paths: List of paths to resume files
            
        Returns:
            Dictionary mapping file paths to parsed resume data
        """
        futures = {self.executor.submit(self.parse_single_resume, path): path for path in file_paths}
        results = {}
        
        for future in as_completed(futures):
            file_path = futures[future]
            try:
                results[file_path] = future.result()
                logger.info(f"Completed parsing: {file_path}")
            except Exception as e:
                logger.error(f"Failed to parse {file_path}: {str(e)}")
                results[file_path] = None
        
        return results
    
    def shutdown(self):
        """Shutdown the thread pool"""
        self.executor.shutdown(wait=True)


class ParallelResumeAnalysis:
    """
    Combined parallel analysis of PDFs and resumes.
    Orchestrates reading, parsing, and analyzing multiple resumes simultaneously.
    """
    
    def __init__(self, num_pdf_threads: int = 3, num_parser_threads: int = 2):
        """
        Initialize the parallel analyzer
        
        Args:
            num_pdf_threads: Number of threads for PDF reading
            num_parser_threads: Number of threads for resume parsing
        """
        self.pdf_reader = MultiThreadedPDFReader(num_threads=num_pdf_threads)
        self.parser = MultiThreadedResumeParser(num_threads=num_parser_threads)
        self.parallel_executor = ParallelExecutor(max_workers=4)
    
    def analyze_single_resume(self, file_path: str) -> Optional[Dict[str, Any]]:
        """
        Analyze a single resume (read and parse in parallel)
        
        Args:
            file_path: Path to the resume file
            
        Returns:
            Dictionary with 'text' and 'data' keys
        """
        try:
            # Execute reading and parsing tasks in parallel
            tasks = {
                'text': (self.pdf_reader.read_pdf, (file_path,), {}),
                'data': (self.parser.parse_single_resume, (file_path,), {})
            }
            
            results = self.parallel_executor.run_parallel(tasks)
            
            if results['data']:
                results['data']['raw_text'] = results['text']
            
            logger.info(f"Completed analysis: {file_path}")
            return results['data']
        
        except Exception as e:
            logger.error(f"Error analyzing resume {file_path}: {str(e)}")
            return None
    
    def analyze_multiple_resumes(self, file_paths: List[str]) -> Dict[str, Optional[Dict]]:
        """
        Analyze multiple resumes in parallel
        
        Args:
            file_paths: List of paths to resume files
            
        Returns:
            Dictionary mapping file paths to analysis results
        """
        futures = {}
        executor = ThreadPoolExecutor(max_workers=min(3, len(file_paths)))
        
        for file_path in file_paths:
            future = executor.submit(self.analyze_single_resume, file_path)
            futures[file_path] = future
        
        results = {}
        for file_path, future in futures.items():
            try:
                results[file_path] = future.result()
            except Exception as e:
                logger.error(f"Failed to analyze {file_path}: {str(e)}")
                results[file_path] = None
        
        executor.shutdown(wait=True)
        return results
    
    def shutdown(self):
        """Shutdown all resources"""
        self.pdf_reader.shutdown()
        self.parser.shutdown()
        self.parallel_executor.shutdown()


# Global instances for convenient access
_pdf_reader = None
_resume_parser = None
_parallel_analyzer = None


def get_pdf_reader() -> MultiThreadedPDFReader:
    """Get or create the global PDF reader"""
    global _pdf_reader
    if _pdf_reader is None:
        _pdf_reader = MultiThreadedPDFReader()
    return _pdf_reader


def get_resume_parser() -> MultiThreadedResumeParser:
    """Get or create the global resume parser"""
    global _resume_parser
    if _resume_parser is None:
        _resume_parser = MultiThreadedResumeParser()
    return _resume_parser


def get_parallel_analyzer() -> ParallelResumeAnalysis:
    """Get or create the global parallel analyzer"""
    global _parallel_analyzer
    if _parallel_analyzer is None:
        _parallel_analyzer = ParallelResumeAnalysis()
    return _parallel_analyzer

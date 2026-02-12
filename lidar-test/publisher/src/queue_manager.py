"""
Thread-safe queue manager for scan buffering.
Implements backpressure policies and diagnostics.
"""

import queue
import threading
import logging
import time
from typing import Optional, Any
from enum import Enum


logger = logging.getLogger(__name__)


class OverflowPolicy(Enum):
    """Queue overflow handling policy."""
    DROP_OLDEST = "drop_oldest"  # Remove oldest item when full
    DROP_LATEST = "drop_latest"  # Discard new item when full
    BLOCK = "block"              # Block until space available


class QueueManager:
    """
    Thread-safe bounded queue with configurable overflow policy.
    Tracks statistics on queue usage and drops.
    """
    
    def __init__(
        self,
        max_size: int = 10,
        overflow_policy: OverflowPolicy = OverflowPolicy.DROP_OLDEST
    ):
        """
        Args:
            max_size: Maximum queue size
            overflow_policy: How to handle queue overflow
        """
        self.max_size = max_size
        self.overflow_policy = overflow_policy
        
        # Use thread-safe queue
        self.queue = queue.Queue(maxsize=max_size)
        
        # Statistics
        self.total_enqueued = 0
        self.total_dequeued = 0
        self.total_dropped = 0
        self.lock = threading.Lock()
        
        logger.info(
            f"QueueManager initialized: max_size={max_size}, "
            f"policy={overflow_policy.value}"
        )
    
    def put(self, item: Any, timeout: float = 0.0) -> bool:
        """
        Put an item into the queue.
        
        Args:
            item: Item to enqueue
            timeout: Timeout in seconds (0 for non-blocking)
            
        Returns:
            True if item was enqueued, False if dropped
        """
        with self.lock:
            self.total_enqueued += 1
        
        try:
            if self.overflow_policy == OverflowPolicy.BLOCK:
                # Blocking put
                self.queue.put(item, block=True, timeout=timeout if timeout > 0 else None)
                return True
            
            elif self.overflow_policy == OverflowPolicy.DROP_LATEST:
                # Try non-blocking put, drop if full
                try:
                    self.queue.put(item, block=False)
                    return True
                except queue.Full:
                    with self.lock:
                        self.total_dropped += 1
                    logger.debug("Queue full, dropping latest item")
                    return False
            
            elif self.overflow_policy == OverflowPolicy.DROP_OLDEST:
                # Remove oldest and add new
                if self.queue.full():
                    try:
                        # Remove oldest
                        self.queue.get(block=False)
                        with self.lock:
                            self.total_dropped += 1
                            self.total_dequeued += 1
                        logger.debug("Queue full, dropping oldest item")
                    except queue.Empty:
                        pass
                
                # Add new item
                self.queue.put(item, block=False)
                return True
        
        except Exception as e:
            logger.error(f"Error in queue put: {e}")
            return False
    
    def get(self, timeout: float = 0.0) -> Optional[Any]:
        """
        Get an item from the queue.
        
        Args:
            timeout: Timeout in seconds (0 for non-blocking)
            
        Returns:
            Item from queue, or None if empty/timeout
        """
        try:
            block = timeout > 0
            item = self.queue.get(block=block, timeout=timeout if block else None)
            
            with self.lock:
                self.total_dequeued += 1
            
            return item
        
        except queue.Empty:
            return None
        
        except Exception as e:
            logger.error(f"Error in queue get: {e}")
            return None
    
    def size(self) -> int:
        """
        Get current queue size.
        
        Returns:
            Number of items in queue
        """
        return self.queue.qsize()
    
    def is_empty(self) -> bool:
        """Check if queue is empty."""
        return self.queue.empty()
    
    def is_full(self) -> bool:
        """Check if queue is full."""
        return self.queue.full()
    
    def clear(self):
        """Clear all items from queue."""
        cleared_count = 0
        while not self.queue.empty():
            try:
                self.queue.get(block=False)
                cleared_count += 1
            except queue.Empty:
                break
        
        if cleared_count > 0:
            logger.info(f"Cleared {cleared_count} items from queue")
    
    def get_statistics(self) -> dict:
        """
        Get queue statistics.
        
        Returns:
            Dictionary with statistics
        """
        with self.lock:
            return {
                'current_size': self.size(),
                'max_size': self.max_size,
                'total_enqueued': self.total_enqueued,
                'total_dequeued': self.total_dequeued,
                'total_dropped': self.total_dropped,
                'drop_rate': (
                    self.total_dropped / max(1, self.total_enqueued)
                    if self.total_enqueued > 0 else 0.0
                )
            }
    
    def reset_statistics(self):
        """Reset queue statistics."""
        with self.lock:
            self.total_enqueued = 0
            self.total_dequeued = 0
            self.total_dropped = 0


class RateLimitedQueue(QueueManager):
    """
    Queue manager with rate limiting on dequeue operations.
    Useful for controlling output rate.
    """
    
    def __init__(
        self,
        max_size: int = 10,
        overflow_policy: OverflowPolicy = OverflowPolicy.DROP_OLDEST,
        max_rate_hz: float = 10.0
    ):
        """
        Args:
            max_size: Maximum queue size
            overflow_policy: How to handle queue overflow
            max_rate_hz: Maximum dequeue rate in Hz
        """
        super().__init__(max_size, overflow_policy)
        
        self.max_rate_hz = max_rate_hz
        self.min_interval = 1.0 / max_rate_hz if max_rate_hz > 0 else 0.0
        self.last_get_time = 0.0
        self.rate_lock = threading.Lock()
        
        logger.info(f"Rate limiting enabled: {max_rate_hz} Hz")
    
    def get(self, timeout: float = 0.0) -> Optional[Any]:
        """
        Get an item from queue with rate limiting.
        Will block if rate limit not satisfied.
        
        Args:
            timeout: Timeout in seconds (0 for non-blocking)
            
        Returns:
            Item from queue, or None if empty/timeout
        """
        # Check rate limit
        with self.rate_lock:
            current_time = time.time()
            elapsed = current_time - self.last_get_time
            
            if elapsed < self.min_interval:
                # Need to wait
                wait_time = self.min_interval - elapsed
                if timeout == 0:
                    # Non-blocking mode, can't wait
                    return None
                time.sleep(wait_time)
            
            # Update last get time
            self.last_get_time = time.time()
        
        # Get from queue
        return super().get(timeout)


class MultiQueue:
    """
    Manages multiple queues (e.g., separate queues for different priorities).
    """
    
    def __init__(self, num_queues: int = 2, max_size: int = 10):
        """
        Args:
            num_queues: Number of separate queues
            max_size: Maximum size for each queue
        """
        self.queues = [
            QueueManager(max_size=max_size)
            for _ in range(num_queues)
        ]
        self.num_queues = num_queues
    
    def put(self, item: Any, queue_index: int = 0) -> bool:
        """
        Put item into specific queue.
        
        Args:
            item: Item to enqueue
            queue_index: Which queue to use
            
        Returns:
            True if enqueued successfully
        """
        if 0 <= queue_index < self.num_queues:
            return self.queues[queue_index].put(item)
        return False
    
    def get(self, queue_index: int = 0, timeout: float = 0.0) -> Optional[Any]:
        """
        Get item from specific queue.
        
        Args:
            queue_index: Which queue to use
            timeout: Timeout in seconds
            
        Returns:
            Item from queue or None
        """
        if 0 <= queue_index < self.num_queues:
            return self.queues[queue_index].get(timeout)
        return None
    
    def get_any(self, timeout: float = 0.0) -> Optional[tuple[int, Any]]:
        """
        Get item from any queue (priority-based).
        Checks queues in order.
        
        Args:
            timeout: Timeout in seconds
            
        Returns:
            (queue_index, item) tuple or None
        """
        for i, q in enumerate(self.queues):
            item = q.get(timeout=0)
            if item is not None:
                return (i, item)
        
        # Nothing available
        if timeout > 0:
            time.sleep(timeout)
        
        return None
